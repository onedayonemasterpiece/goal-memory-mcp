-- Canonical append-only memory content and typed provenance.
-- Domain-event idempotency receipts and semantic projections are owned by
-- their separate tasks; this migration creates neither a second ledger nor
-- an indexing worker/queue.

CREATE TABLE goal_memory.memory_entries (
    memory_id TEXT PRIMARY KEY CHECK (btrim(memory_id) <> ''),
    principal_ref TEXT NOT NULL CHECK (btrim(principal_ref) <> ''),
    scope TEXT NOT NULL
        CHECK (scope IN ('global', 'project', 'role')),
    project_id TEXT,
    goal_id TEXT,
    role_keys TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    content TEXT NOT NULL
        CHECK (char_length(content) BETWEEN 1 AND 16000),
    author_label TEXT NOT NULL
        CHECK (author_label IN ('assertion', 'observation', 'inference', 'unknown')),
    content_sha256 CHAR(64) NOT NULL
        CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT memory_entries_scope_fields_ck CHECK (
        (
            scope = 'global'
            AND project_id IS NULL
            AND goal_id IS NULL
            AND cardinality(role_keys) = 0
        )
        OR
        (
            scope = 'project'
            AND project_id IS NOT NULL
            AND btrim(project_id) <> ''
            AND cardinality(role_keys) = 0
        )
        OR
        (
            scope = 'role'
            AND project_id IS NOT NULL
            AND btrim(project_id) <> ''
            AND cardinality(role_keys) BETWEEN 1 AND 8
        )
    ),
    CONSTRAINT memory_entries_role_keys_ck CHECK (
        array_position(role_keys, '') IS NULL
        AND array_position(role_keys, NULL) IS NULL
    )
);

CREATE TABLE goal_memory.memory_source_refs (
    memory_id TEXT NOT NULL,
    ordinal SMALLINT NOT NULL CHECK (ordinal BETWEEN 0 AND 15),
    reference_type TEXT NOT NULL
        CHECK (reference_type IN (
            'repo_file',
            'git_commit',
            'provider_operation',
            'message',
            'artifact',
            'external_uri',
            'other'
        )),
    reference_id TEXT NOT NULL
        CHECK (char_length(btrim(reference_id)) BETWEEN 1 AND 1024),
    source_revision TEXT
        CHECK (source_revision IS NULL OR char_length(btrim(source_revision)) BETWEEN 1 AND 256),
    PRIMARY KEY (memory_id, ordinal),
    CONSTRAINT memory_source_refs_entry_fk
        FOREIGN KEY (memory_id)
        REFERENCES goal_memory.memory_entries (memory_id)
        ON DELETE RESTRICT
);

-- A missing revision is represented as NULL; empty revisions are invalid, so
-- the expression index makes NULL and a concrete revision distinct while
-- rejecting duplicate (type, id, revision) tuples for one memory entry.
CREATE UNIQUE INDEX memory_source_refs_identity_uidx
    ON goal_memory.memory_source_refs (
        memory_id,
        reference_type,
        reference_id,
        COALESCE(source_revision, '')
    );

CREATE INDEX memory_entries_principal_scope_created_idx
    ON goal_memory.memory_entries (principal_ref, scope, created_at DESC);

CREATE INDEX memory_entries_project_goal_created_idx
    ON goal_memory.memory_entries (project_id, goal_id, created_at DESC);

CREATE INDEX memory_entries_role_keys_gin_idx
    ON goal_memory.memory_entries USING GIN (role_keys);

-- The exact text-search expression is intentionally explicit and stable.
-- Search queries must use the same 'simple' configuration to use this index.
CREATE INDEX memory_entries_content_fts_gin_idx
    ON goal_memory.memory_entries USING GIN (to_tsvector('simple', content));

CREATE INDEX memory_source_refs_lookup_idx
    ON goal_memory.memory_source_refs (reference_type, reference_id);

-- Reuse the append-only trigger function already installed by migration 0002.
CREATE TRIGGER memory_entries_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.memory_entries
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER memory_source_refs_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.memory_source_refs
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();
