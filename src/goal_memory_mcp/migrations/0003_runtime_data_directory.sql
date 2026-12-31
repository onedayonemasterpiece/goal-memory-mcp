-- Restricted PostgreSQL data-directory accessor for generation attestation.
-- Only this NOLOGIN function owner inherits pg_read_all_settings. Serving login
-- roles receive no broad settings membership; their EXECUTE grants are added
-- only after the actual target role identities have been independently verified.

CREATE ROLE goal_memory_attestation_owner
    NOLOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

GRANT pg_read_all_settings TO goal_memory_attestation_owner;

-- ALTER FUNCTION OWNER requires the prospective owner to have CREATE on the
-- containing schema. The grant is temporary and is revoked before commit.
GRANT CREATE ON SCHEMA goal_memory TO goal_memory_attestation_owner;

-- CREATEROLE-created roles grant their creator ADMIN but not SET by default.
-- Grant SET only, without inheriting pg_read_all_settings, for this transfer.
GRANT goal_memory_attestation_owner TO CURRENT_USER
    WITH INHERIT FALSE, SET TRUE;

CREATE FUNCTION goal_memory.runtime_data_directory()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
    SELECT pg_catalog.current_setting('data_directory')
$function$;

ALTER FUNCTION goal_memory.runtime_data_directory()
    OWNER TO goal_memory_attestation_owner;

REVOKE goal_memory_attestation_owner FROM CURRENT_USER;
REVOKE CREATE ON SCHEMA goal_memory FROM goal_memory_attestation_owner;

-- Default function EXECUTE is granted to PUBLIC; remove it. Exact reader and
-- writer EXECUTE grants require the target's verified role names and are
-- deliberately not guessed in this source-only migration.
REVOKE ALL ON FUNCTION goal_memory.runtime_data_directory() FROM PUBLIC;
