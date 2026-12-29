CREATE TABLE goal_memory.runtime_identity (
    singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton IS TRUE),
    target_owner TEXT NOT NULL CHECK (btrim(target_owner) <> ''),
    target_id TEXT NOT NULL CHECK (btrim(target_id) <> ''),
    database_generation TEXT NOT NULL CHECK (btrim(database_generation) <> ''),
    writer_generation TEXT NOT NULL CHECK (btrim(writer_generation) <> ''),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
