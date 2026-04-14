"use client";
import { useState, useRef, useEffect } from "react";

const API = "http://localhost:8000";

type Msg = { role: "user" | "assistant"; content: string };

export default function Home() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [indexed, setIndexed] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs]);

  async function buildIndex() {
    setLoading(true);
    try {
      const res = await fetch(`${API}/index`, { method: "POST" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setIndexed(true);
    } catch (e) {
      alert(`インデックス構築に失敗しました: ${e}`);
    } finally {
      setLoading(false);
    }
  }

  async function send() {
    if (!input.trim() || loading) return;
    const next: Msg[] = [...msgs, { role: "user", content: input }];
    setMsgs(next);
    setInput("");
    setLoading(true);

    const res = await fetch(`${API}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: next }),
    });
    const data = await res.json();
    setMsgs(prev => [...prev, { role: "assistant", content: data.reply }]);
    setLoading(false);
  }

  return (
    <main style={{ maxWidth: 720, margin: "0 auto", padding: "24px 16px", fontFamily: "sans-serif" }}>
      <h1 style={{ fontSize: 20, marginBottom: 8 }}>自治体マッチング RAG</h1>

      {!indexed && (
        <button onClick={buildIndex} disabled={loading}
          style={{ padding: "8px 20px", marginBottom: 16, cursor: "pointer" }}>
          {loading ? "インデックス構築中..." : "① まずインデックスを構築する"}
        </button>
      )}

      <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 16, minHeight: 300, marginBottom: 12 }}>
        {msgs.map((m, i) => (
          <div key={i} style={{ marginBottom: 12, textAlign: m.role === "user" ? "right" : "left" }}>
            <span style={{
              display: "inline-block", padding: "8px 12px", borderRadius: 8, maxWidth: "80%",
              background: m.role === "user" ? "#0070f3" : "#f0f0f0",
              color: m.role === "user" ? "#fff" : "#000",
              whiteSpace: "pre-wrap", fontSize: 14
            }}>{m.content}</span>
          </div>
        ))}
        {loading && <div style={{ color: "#888", fontSize: 13 }}>回答中...</div>}
        <div ref={bottom} />
      </div>

      <div style={{ display: "flex", gap: 8 }}>
        <input value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && send()}
          placeholder="自治体について質問してください..."
          style={{ flex: 1, padding: "8px 12px", borderRadius: 6, border: "1px solid #ccc", fontSize: 14 }}
        />
        <button onClick={send} disabled={!indexed || loading || !input.trim()}
          style={{ padding: "8px 16px", cursor: "pointer" }}>送信</button>
      </div>
    </main>
  );
}
