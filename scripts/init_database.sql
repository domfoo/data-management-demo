-- RenovAIte demo: database bootstrap.
-- Runs automatically on first start of the postgres container.
-- The application schema itself is created by the notebook via SQLAlchemy,
-- so the schema evolution stays visible in the demo.

CREATE EXTENSION IF NOT EXISTS vector;
