import json, os, traceback
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
import psycopg2
from pgvector.psycopg2 import register_vector

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_openai():
    load_dotenv(override=True)
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])

def get_conn():
    load_dotenv(override=True)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    register_vector(conn)
    return conn

# ---------- テキスト変換 ----------
def to_text(m: dict) -> str:
    h, ls, ha = m["hunting"], m["hunting"]["license_support"], m["hunting"]["hunter_association"]
    mg, cc = m["migration_support"], m["childcare"]
    return f"""自治体名：{m['name']}（{m['prefecture']} / {m['region']}地方）
人口：約{m['population']:,}人

【狩猟関連】
補助金：{'あり ' + str(ls['subsidy_amount']) + '円' if ls['available'] else 'なし'}
対象免許：{', '.join(ls['target_license_types']) if ls['available'] else '-'}
備考：{ls.get('notes','')}
猟友会：{'あり / ' + ha['name'] + ' 約' + str(ha.get('member_count_approx','?')) + '名' if ha['exists'] else 'なし'}
猟場：{h['hunting_area_notes']}
対象動物：{', '.join(h['target_animals'])}
ジビエ：{h['game_meat_activity']['notes'] if h['game_meat_activity']['exists'] else 'なし'}

【移住支援】
移住補助：{'あり' if mg['relocation_subsidy'] else 'なし'} / 住宅支援：{'あり' if mg['housing_support'] else 'なし'}
{mg['notes']}

【子育て・妊活】
不妊治療補助：{'あり（上限' + str(cc.get('subsidy_amount','?')) + '円）' if cc['fertility_treatment_support'] else 'なし'}
保育料軽減：{'あり' if cc['childcare_fee_reduction'] else 'なし'}
{cc['notes']}

タグ：{', '.join(m['tags'])}"""

# ---------- インデックス構築 ----------
@app.post("/index")
def build_index():
    try:
        with open("data/municipalities.json") as f:
            data = json.load(f)

        conn = get_conn()
        cur = conn.cursor()
        for m in data:
            text = to_text(m)
            vec = get_openai().embeddings.create(
                input=text, model="text-embedding-3-small"
            ).data[0].embedding

            cur.execute("""
                INSERT INTO municipalities (id, name, prefecture, content, embedding, metadata)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE
                  SET content=EXCLUDED.content,
                      embedding=EXCLUDED.embedding,
                      metadata=EXCLUDED.metadata
            """, (m["id"], m["name"], m["prefecture"], text, vec, json.dumps(m)))

        conn.commit()
        cur.close(); conn.close()
        return {"indexed": len(data)}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e), "detail": traceback.format_exc()})

# ---------- チャット（RAG） ----------
class ChatRequest(BaseModel):
    messages: list[dict]  # [{"role":"user","content":"..."}]

SYSTEM = """あなたは日本の自治体情報に詳しいアシスタントです。
提供された自治体情報のみを根拠として正確に答えてください。
情報が不足している場合は正直にその旨を伝えてください。
回答の最後に【参照】として自治体名を明記してください。"""

@app.post("/chat")
def chat(req: ChatRequest):
    # 最新のユーザー発言をベクトル化して検索
    last_query = next(
        m["content"] for m in reversed(req.messages) if m["role"] == "user"
    )
    print('')
    ai = get_openai()
    q_vec = ai.embeddings.create(
        input=last_query, model="text-embedding-3-small"
    ).data[0].embedding

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT name, content, 1 - (embedding <=> %s::vector) AS similarity
        FROM municipalities
        ORDER BY embedding <=> %s::vector
        LIMIT 3
    """, (q_vec, q_vec))
    rows = cur.fetchall()
    cur.close(); conn.close()

    context = "\n\n────\n\n".join(r[1] for r in rows)
    messages = [
        {"role": "system", "content": SYSTEM + "\n\n【自治体データ】\n" + context},
        *req.messages
    ]
    res = ai.chat.completions.create(
        model="gpt-4o", messages=messages, temperature=0
    )
    return {
        "reply": res.choices[0].message.content,
        "sources": [r[0] for r in rows],
    }

@app.get("/health")
def health():
    return {"status": "ok"}
