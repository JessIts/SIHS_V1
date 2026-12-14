
CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS rag;

CREATE TABLE IF NOT EXISTS rag.fragmentos (
    id         SERIAL PRIMARY KEY,
    documento  TEXT        NOT NULL,           -- nombre del archivo
    pagina     INTEGER     NOT NULL,           -- página del PDF (desde 1)
    orden      INTEGER     NOT NULL,           -- posición del fragmento dentro de la página
    contenido  TEXT        NOT NULL,
    embedding  VECTOR(384) NOT NULL,           -- 384 = dimensión del modelo de embeddings
    creado_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (documento, pagina, orden)
);

-- Índice para buscar por similitud de coseno (operador <=>)
CREATE INDEX IF NOT EXISTS ix_fragmentos_embedding
    ON rag.fragmentos USING hnsw (embedding vector_cosine_ops);
