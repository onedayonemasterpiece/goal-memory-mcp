-- Canonical Goal records; domain facts are not journal/memory rows.
-- Goal revisions, metric definitions/observations and criteria are immutable.
-- Lifecycle state/current revision are the mutable head on the stable Goal identity.

CREATE TABLE goal_memory.goals (
    goal_id TEXT PRIMARY KEY CHECK (btrim(goal_id) <> ''),
    project_id TEXT NOT NULL CHECK (btrim(project_id) <> ''),
    lifecycle_state TEXT NOT NULL DEFAULT 'draft'
        CHECK (lifecycle_state IN ('draft', 'active', 'paused', 'achieved', 'abandoned')),
    current_revision INTEGER NOT NULL CHECK (current_revision > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE goal_memory.goal_revisions (
    goal_id TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    owner_principal_ref TEXT NOT NULL CHECK (btrim(owner_principal_ref) <> ''),
    title TEXT NOT NULL CHECK (btrim(title) <> ''),
    outcome TEXT NOT NULL CHECK (btrim(outcome) <> ''),
    source_ref_type TEXT NOT NULL
        CHECK (source_ref_type IN ('repo_file', 'git_commit', 'provider_operation', 'message', 'artifact', 'external_uri', 'other')),
    source_ref_id TEXT NOT NULL CHECK (btrim(source_ref_id) <> ''),
    source_ref_revision TEXT,
    change_reason TEXT NOT NULL CHECK (btrim(change_reason) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (goal_id, revision),
    CONSTRAINT goal_revisions_goal_fk
        FOREIGN KEY (goal_id) REFERENCES goal_memory.goals (goal_id) ON DELETE RESTRICT
);

-- The initial Goal head and revision are inserted in one deferred-FK transaction.
ALTER TABLE goal_memory.goals
    ADD CONSTRAINT goals_current_revision_fk
    FOREIGN KEY (goal_id, current_revision)
    REFERENCES goal_memory.goal_revisions (goal_id, revision)
    DEFERRABLE INITIALLY DEFERRED;

CREATE TABLE goal_memory.goal_metrics (
    goal_id TEXT NOT NULL,
    metric_id TEXT NOT NULL CHECK (btrim(metric_id) <> ''),
    metric_revision INTEGER NOT NULL CHECK (metric_revision > 0),
    defined_in_goal_revision INTEGER NOT NULL CHECK (defined_in_goal_revision > 0),
    name TEXT NOT NULL CHECK (btrim(name) <> ''),
    definition TEXT NOT NULL CHECK (btrim(definition) <> ''),
    target_spec JSONB NOT NULL,
    unit TEXT,
    window_spec JSONB,
    source_ref_type TEXT NOT NULL
        CHECK (source_ref_type IN ('repo_file', 'git_commit', 'provider_operation', 'message', 'artifact', 'external_uri', 'other')),
    source_ref_id TEXT NOT NULL CHECK (btrim(source_ref_id) <> ''),
    source_ref_revision TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (goal_id, metric_id, metric_revision),
    CONSTRAINT goal_metrics_goal_revision_fk
        FOREIGN KEY (goal_id, defined_in_goal_revision)
        REFERENCES goal_memory.goal_revisions (goal_id, revision) ON DELETE RESTRICT
);

CREATE TABLE goal_memory.goal_metric_observations (
    observation_id TEXT PRIMARY KEY CHECK (btrim(observation_id) <> ''),
    goal_id TEXT NOT NULL,
    metric_id TEXT NOT NULL,
    metric_revision INTEGER NOT NULL CHECK (metric_revision > 0),
    value JSONB NOT NULL,
    unit TEXT,
    measured_at TIMESTAMPTZ NOT NULL,
    period_start TIMESTAMPTZ,
    period_end TIMESTAMPTZ,
    source_ref_type TEXT NOT NULL
        CHECK (source_ref_type IN ('repo_file', 'git_commit', 'provider_operation', 'message', 'artifact', 'external_uri', 'other')),
    source_ref_id TEXT NOT NULL CHECK (btrim(source_ref_id) <> ''),
    source_ref_revision TEXT,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CHECK (
        (period_start IS NULL AND period_end IS NULL)
        OR
        (period_start IS NOT NULL AND period_end IS NOT NULL AND period_start <= period_end)
    ),
    CONSTRAINT goal_metric_observations_metric_fk
        FOREIGN KEY (goal_id, metric_id, metric_revision)
        REFERENCES goal_memory.goal_metrics (goal_id, metric_id, metric_revision) ON DELETE RESTRICT
);

CREATE TABLE goal_memory.goal_acceptance_criteria (
    goal_id TEXT NOT NULL,
    criterion_id TEXT NOT NULL CHECK (btrim(criterion_id) <> ''),
    criterion_revision INTEGER NOT NULL CHECK (criterion_revision > 0),
    defined_in_goal_revision INTEGER NOT NULL CHECK (defined_in_goal_revision > 0),
    criterion_kind TEXT NOT NULL CHECK (criterion_kind IN ('success', 'guardrail')),
    statement TEXT NOT NULL CHECK (btrim(statement) <> ''),
    source_ref_type TEXT NOT NULL
        CHECK (source_ref_type IN ('repo_file', 'git_commit', 'provider_operation', 'message', 'artifact', 'external_uri', 'other')),
    source_ref_id TEXT NOT NULL CHECK (btrim(source_ref_id) <> ''),
    source_ref_revision TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (goal_id, criterion_id, criterion_revision),
    CONSTRAINT goal_acceptance_criteria_goal_revision_fk
        FOREIGN KEY (goal_id, defined_in_goal_revision)
        REFERENCES goal_memory.goal_revisions (goal_id, revision) ON DELETE RESTRICT
);

-- These records are historical facts. Corrections append a new revision/observation.
CREATE FUNCTION goal_memory.reject_immutable_row_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Goal history rows are append-only'
        USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER goal_revisions_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.goal_revisions
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER goal_metrics_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.goal_metrics
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER goal_metric_observations_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.goal_metric_observations
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();

CREATE TRIGGER goal_acceptance_criteria_are_immutable
    BEFORE UPDATE OR DELETE ON goal_memory.goal_acceptance_criteria
    FOR EACH ROW EXECUTE FUNCTION goal_memory.reject_immutable_row_mutation();
