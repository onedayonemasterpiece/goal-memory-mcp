-- Goal Memory-owned semantic projection state and pgvector chunks.
-- The pgvector extension must be installed by the trusted target owner before
-- this migration runs. This migration deliberately does not CREATE EXTENSION,
-- choose a model, pin dimensions, create an ANN index, or provision grants.
-- Append-time PENDING rows are created in the canonical memory append transaction
-- by GM-0303/GM-0524; this migration only defines their durable storage.

CREATE TABLE goal_memory.memory_projection_states (
    memory_id TEXT NOT NULL,
    source_revision TEXT NOT NULL
        CHECK (source_revision ~ '^[0-9a-f]{64}$'),
    model_space_id TEXT NOT NULL
        CHECK (char_length(btrim(model_space_id)) BETWEEN 1 AND 256),
    model_revision TEXT NOT NULL
        CHECK (char_length(btrim(model_revision)) BETWEEN 1 AND 256),
    dimensions INTEGER NOT NULL CHECK (dimensions > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'ready', 'error')),
    chunk_count INTEGER NOT NULL DEFAULT 0 CHECK (chunk_count >= 0),
    error_code TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (memory_id, source_revision, model_space_id, model_revision),
    CONSTRAINT memory_projection_states_memory_fk
        FOREIGN KEY (memory_id)
        REFERENCES goal_memory.memory_entries (memory_id)
        ON DELETE RESTRICT,
    CONSTRAINT memory_projection_states_error_ck CHECK (
        (status = 'error') = (error_code IS NOT NULL)
    ),
    CONSTRAINT memory_projection_states_model_identity_ck CHECK (
        model_space_id = btrim(model_space_id)
        AND model_revision = btrim(model_revision)
    )
);

CREATE TABLE goal_memory.memory_projection_chunks (
    projection_key TEXT PRIMARY KEY
        CHECK (projection_key ~ '^[0-9a-f]{64}$'),
    memory_id TEXT NOT NULL,
    source_revision TEXT NOT NULL
        CHECK (source_revision ~ '^[0-9a-f]{64}$'),
    model_space_id TEXT NOT NULL,
    model_revision TEXT NOT NULL,
    dimensions INTEGER NOT NULL CHECK (dimensions > 0),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    chunk_text TEXT NOT NULL
        CHECK (char_length(chunk_text) BETWEEN 1 AND 16000),
    embedding vector NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT memory_projection_chunks_state_fk
        FOREIGN KEY (
            memory_id, source_revision, model_space_id, model_revision
        )
        REFERENCES goal_memory.memory_projection_states (
            memory_id, source_revision, model_space_id, model_revision
        )
        ON DELETE RESTRICT,
    CONSTRAINT memory_projection_chunks_ordinal_uidx UNIQUE (
        memory_id, source_revision, model_space_id, model_revision, ordinal
    ),
    CONSTRAINT memory_projection_chunks_dimensions_ck CHECK (
        vector_dims(embedding) = dimensions
    )
);
