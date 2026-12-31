-- Automatically executed by the PostgreSQL entrypoint on first volume initialization.
-- Ensures the pgvector extension is enabled in the legacyx_db database.
CREATE EXTENSION IF NOT EXISTS vector;
