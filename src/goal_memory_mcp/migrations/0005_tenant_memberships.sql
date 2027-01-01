-- Trusted principal, tenant/project membership history and the single domain receipt ledger.
-- This is Goal Memory-owned schema only; trusted bootstrap and runtime authorization
-- are composed by GM-0015/GM-0524, with live roles/grants owned by GM-0206.

CREATE TABLE goal_memory.principals (
    principal_ref TEXT PRIMARY KEY CHECK (btrim(principal_ref) <> ''),
    issuer TEXT NOT NULL CHECK (btrim(issuer) <> ''),
    subject TEXT NOT NULL CHECK (btrim(subject) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT principals_issuer_subject_uidx UNIQUE (issuer, subject)
);

CREATE TABLE goal_memory.tenants (
    tenant_id TEXT PRIMARY KEY CHECK (btrim(tenant_id) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE goal_memory.projects (
    project_id TEXT PRIMARY KEY CHECK (btrim(project_id) <> ''),
    tenant_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT projects_tenant_fk
        FOREIGN KEY (tenant_id) REFERENCES goal_memory.tenants (tenant_id)
        ON DELETE RESTRICT
);

CREATE INDEX projects_tenant_idx
    ON goal_memory.projects (tenant_id, project_id);

CREATE TABLE goal_memory.tenant_memberships (
    membership_ref TEXT PRIMARY KEY CHECK (btrim(membership_ref) <> ''),
    tenant_id TEXT NOT NULL,
    principal_ref TEXT NOT NULL,
    current_revision INTEGER NOT NULL CHECK (current_revision > 0),
    state TEXT NOT NULL CHECK (state IN ('active', 'revoked')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT tenant_memberships_identity_uidx UNIQUE (tenant_id, principal_ref),
    CONSTRAINT tenant_memberships_tenant_fk
        FOREIGN KEY (tenant_id) REFERENCES goal_memory.tenants (tenant_id)
        ON DELETE RESTRICT,
    CONSTRAINT tenant_memberships_principal_fk
        FOREIGN KEY (principal_ref) REFERENCES goal_memory.principals (principal_ref)
        ON DELETE RESTRICT
);

CREATE TABLE goal_memory.tenant_membership_revisions (
    membership_ref TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    tenant_role TEXT NOT NULL CHECK (tenant_role IN ('member', 'tenant_owner')),
    state TEXT NOT NULL CHECK (state IN ('active', 'revoked')),
    actor_principal_ref TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (btrim(reason) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (membership_ref, revision),
    CONSTRAINT tenant_membership_revisions_identity_state_uidx
        UNIQUE (membership_ref, revision, state),
    CONSTRAINT tenant_membership_revisions_head_fk
        FOREIGN KEY (membership_ref)
        REFERENCES goal_memory.tenant_memberships (membership_ref)
        ON DELETE RESTRICT,
    CONSTRAINT tenant_membership_revisions_actor_fk
        FOREIGN KEY (actor_principal_ref)
        REFERENCES goal_memory.principals (principal_ref)
        ON DELETE RESTRICT
);

ALTER TABLE goal_memory.tenant_memberships
    ADD CONSTRAINT tenant_memberships_current_revision_fk
    FOREIGN KEY (membership_ref, current_revision, state)
    REFERENCES goal_memory.tenant_membership_revisions (membership_ref, revision, state)
    DEFERRABLE INITIALLY DEFERRED;

CREATE INDEX tenant_memberships_tenant_state_idx
    ON goal_memory.tenant_memberships (tenant_id, state, membership_ref);

CREATE TABLE goal_memory.project_memberships (
    membership_ref TEXT PRIMARY KEY CHECK (btrim(membership_ref) <> ''),
    project_id TEXT NOT NULL,
    principal_ref TEXT NOT NULL,
    current_revision INTEGER NOT NULL CHECK (current_revision > 0),
    state TEXT NOT NULL CHECK (state IN ('active', 'revoked')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT project_memberships_identity_uidx UNIQUE (project_id, principal_ref),
    CONSTRAINT project_memberships_project_fk
        FOREIGN KEY (project_id) REFERENCES goal_memory.projects (project_id)
        ON DELETE RESTRICT,
    CONSTRAINT project_memberships_principal_fk
        FOREIGN KEY (principal_ref) REFERENCES goal_memory.principals (principal_ref)
        ON DELETE RESTRICT
);

CREATE TABLE goal_memory.project_membership_revisions (
    membership_ref TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    project_permission TEXT NOT NULL
        CHECK (project_permission IN ('reader', 'contributor', 'maintainer')),
    state TEXT NOT NULL CHECK (state IN ('active', 'revoked')),
    actor_principal_ref TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (btrim(reason) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (membership_ref, revision),
    CONSTRAINT project_membership_revisions_identity_state_uidx
        UNIQUE (membership_ref, revision, state),
    CONSTRAINT project_membership_revisions_head_fk
        FOREIGN KEY (membership_ref)
        REFERENCES goal_memory.project_memberships (membership_ref)
        ON DELETE RESTRICT,
    CONSTRAINT project_membership_revisions_actor_fk
        FOREIGN KEY (actor_principal_ref)
        REFERENCES goal_memory.principals (principal_ref)
        ON DELETE RESTRICT
);

ALTER TABLE goal_memory.project_memberships
    ADD CONSTRAINT project_memberships_current_revision_fk
    FOREIGN KEY (membership_ref, current_revision, state)
    REFERENCES goal_memory.project_membership_revisions (membership_ref, revision, state)
    DEFERRABLE INITIALLY DEFERRED;

CREATE INDEX project_memberships_project_state_idx
    ON goal_memory.project_memberships (project_id, state, membership_ref);

-- One project-scoped receipt ledger for every domain mutation, including
-- trusted initial-owner/project bootstrap and membership grant/revoke.
CREATE TABLE goal_memory.domain_events (
    domain_event_id TEXT PRIMARY KEY CHECK (btrim(domain_event_id) <> ''),
    project_id TEXT NOT NULL,
    actor_principal_ref TEXT NOT NULL,
    operation_name TEXT NOT NULL CHECK (btrim(operation_name) <> ''),
    entity_type TEXT NOT NULL CHECK (btrim(entity_type) <> ''),
    entity_id TEXT NOT NULL CHECK (btrim(entity_id) <> ''),
    revision INTEGER NOT NULL CHECK (revision > 0),
    idempotency_key TEXT NOT NULL CHECK (btrim(idempotency_key) <> ''),
    request_digest CHAR(64) NOT NULL CHECK (request_digest ~ '^[0-9a-f]{64}$'),
    source_refs JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(source_refs) = 'array'),
    result_ref JSONB NOT NULL CHECK (jsonb_typeof(result_ref) = 'object'),
    database_generation TEXT NOT NULL CHECK (btrim(database_generation) <> ''),
    writer_generation TEXT NOT NULL CHECK (btrim(writer_generation) <> ''),
    committed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT domain_events_project_idempotency_uidx
        UNIQUE (project_id, idempotency_key),
    CONSTRAINT domain_events_project_fk
        FOREIGN KEY (project_id) REFERENCES goal_memory.projects (project_id)
        ON DELETE RESTRICT,
    CONSTRAINT domain_events_actor_fk
        FOREIGN KEY (actor_principal_ref) REFERENCES goal_memory.principals (principal_ref)
        ON DELETE RESTRICT
);

CREATE INDEX domain_events_entity_revision_idx
    ON goal_memory.domain_events (project_id, entity_type, entity_id, revision);

-- Revision and receipt history is append-only; current membership heads may move.
CREATE TRIGGER tenant_membership_revisions_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.tenant_membership_revisions
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER project_membership_revisions_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.project_membership_revisions
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER domain_events_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.domain_events
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();
