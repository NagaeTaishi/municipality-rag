CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS municipalities (
  id          TEXT PRIMARY KEY,
  name        TEXT NOT NULL,
  prefecture  TEXT NOT NULL,
  content     TEXT NOT NULL,
  embedding   vector(1536),
  metadata    JSONB
);

CREATE INDEX IF NOT EXISTS municipalities_embedding_idx
  ON municipalities USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 10);
