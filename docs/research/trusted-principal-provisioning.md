# Trusted target-principal lookup and provisioning

| Field | Value |
|---|---|
| Task | GM-0525 / revision 1 |
| Status | Accepted source-grounded analysis; additional-principal onboarding design remains open under GM-0549 |
| Date | 2026-12-30 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Exact source baseline | `9248dba8af8a0b600ad1a6030f9102dea01f89cb` |

## Finding

There is **no implemented end-to-end target-principal provisioning or lookup path** in the current repository. The accepted security and membership contracts do define the trust rule, but the code currently stops at injected interfaces:

- The MCP SDK supplies a verified `AccessToken` to the request context. `runtime.py` defines `PrincipalResolver.resolve_principal(access_token)` as a Protocol and requires an injected resolver. No concrete implementation maps the verified identity to a Goal Memory principal row.
- `server.py` constructs the MCP server only when a caller injects `RuntimeAdapters`; its executable `main()` fails closed when adapters are absent. It does not configure a production `TokenVerifier`, resolver or PostgreSQL owner adapter.
- `Settings` has the token issuer and resource/audience, target and PostgreSQL generation settings, but no configured initial-owner identity reference or trusted additional-principal provisioning input.
- The migration directory on this exact main contains only `0001_runtime_identity.sql` and `0002_goal_records.sql`. It does not yet create `principals`, tenant/project membership or `domain_events` tables.
- The accepted membership contract requires an already provisioned opaque `target_principal_ref`. It explicitly forbids creating a principal from caller-supplied `issuer`/`subject` values and says an unknown target is not auto-created.

This is a source-state finding, not evidence that a deployed target failed. No live target, token provider or Goal Memory PostgreSQL instance was exercised.

## Accepted trust boundary

The current accepted security model is sufficient to state what the implementation must preserve:

1. Authentication produces a server-side principal from a verified transport connection. The stable identity key is the pair `(issuer, subject)` from the trusted identity source. Email, display name, mutable username and role text are not identity keys.
2. A verified identity is resolved to an existing canonical Goal Memory `principals` row. Unknown identities fail closed; an unknown subject is not automatically inserted merely because a valid-looking request presents it.
3. The first tenant owner is bound only during trusted target provisioning from an operator-configured, non-secret principal identity reference supplied by the selected authentication adapter. The bootstrap path creates the owner principal/membership and initial event in Goal Memory's database; it must not infer the owner from the first caller.
4. Membership grant/revoke accepts only the opaque reference of an already provisioned principal. Raw issuer/subject claims are not caller inputs and a membership role is never proof of actor authority.

The initial-project analysis additionally requires the configured initial project to be inserted with the tenant, owner and bootstrap receipt in the same trusted Goal Memory PostgreSQL transaction, before readiness/domain requests are served. That closes the empty-tenant context gap; it does not provision additional principals.

## Source inspection

All source paths below were read from canonical `main` at `9248dba8af8a0b600ad1a6030f9102dea01f89cb`, unless an exact blob is listed.

| Source | Exact blob / revision | Relevant evidence |
|---|---|---|
| `src/goal_memory_mcp/runtime.py` | blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b`; 300 lines / 11,218 bytes; SHA-256 `70d9da0a21b33d9f015362c2fd362431844d74676ef4c7af83f53a46435d4e5b` | Defines `AuthenticatedPrincipal(issuer, subject, principal_ref)` and the `PrincipalResolver` Protocol. `RuntimeAdapters` requires the resolver and `TokenVerifier` to be injected. The tool handler passes only the SDK `AccessToken` to the resolver and fails closed on missing/invalid resolution. No concrete resolver or principal provisioning code is present. |
| `src/goal_memory_mcp/config.py` | blob `ac7fd5e6350ec7b14777121574d12805d4758c50`; 119 lines / 4,283 bytes; SHA-256 `ff901f1eda55a5cb9e20bedb1191496671e44a1df8369d4f4af8fd2ebb8e1d38` | Configures auth issuer/audience and target/database generations. No initial owner identity reference or additional-principal provisioning path is configured. |
| `src/goal_memory_mcp/server.py` | blob `e44b012a3239c45a32ace60a695caed02b4fe0f0`; 28 lines / 1,095 bytes; SHA-256 `c5f27f092d49c70ad167b63da4628e9dc5dadc3f03343231bdeda4b1879a7b9d` | The executable path loads settings and refuses to serve when `RuntimeAdapters` are absent. The production TokenVerifier, resolver and database factory remain target-owned injection work. |
| `docs/design/security-model.md` | blob `77f80a6ecd40b962a763973c38880fe2933a16f0`; SHA-256 `c5b624a6898be0ff16642da99eded62851774b0bc54b56803d5631220e0c3c08` | §§2.1–2.2 require verified `(issuer, subject)` and fail-closed lookup; §3.3 reserves first-owner binding for trusted target provisioning; §4.1 says resolve the trusted identity to the canonical principal and explicitly says not to create an unknown subject. |
| `docs/design/access-control-tool-contract.md` (GM-0523 rev. 2) | blob `dfc749f4ea1571c32e982d3d84170bb32d35721d`; accepted artifact SHA-256 `91f3cd737aea66c59b9f1b5bb3cb2a61808458b0563171022646d08b6f94ef99` | §2.3 defines `target_principal_ref` as a locator to an already provisioned principal; unknown targets are not auto-created. §§3.2–3.3 define the fixed grant/revoke scope and revision rules. |
| `docs/research/tenant-first-project-provisioning.md` (GM-0526) | blob `9f9cd676cf9f4490945cb018626beb66723b7df7`; SHA-256 `1507e77c21b1e74767b6429d2ce30f64b28b719207c48c252451acd5a0693bed` | Resolves trusted initial project bootstrap, but explicitly leaves additional target-principal provisioning to GM-0525. |
| `docs/design/mcp-bootstrap-contract.md` | blob `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | The request path derives principal from trusted connection context, authorizes exact scope and reads one coherent Goal Memory PG view. Bootstrap does not accept caller-supplied authority. |
| `src/goal_memory_mcp/migrations/` | exact main tree at `9248dba8af8a0b600ad1a6030f9102dea01f89cb` | Contains only `0001_runtime_identity.sql` (blob `d5047d772332612801e0b35d697083118a508bec`) and `0002_goal_records.sql` (blob `fd0547ae6a97eb1053f4b2edcb2877d0338c0785`); no principals, membership or event-ledger migration exists. |

## Safe implementation boundary

The smallest safe behavior is **lookup-only in the ordinary MCP request path**:

- The selected production TokenVerifier must validate the configured issuer/resource boundary and produce the SDK-verified token context.
- A concrete Goal Memory resolver must map that verified `(issuer, subject)` to one already provisioned `principals` row, returning the opaque `principal_ref`. It must not store bearer tokens, accept identity values from tool arguments, or create a missing principal on read.
- GM-0524 owns the canonical principal table, initial tenant/owner/project provisioning, membership revisions and the single project-scoped `domain_events` receipt. The configured initial owner binding must be committed with that bootstrap state, not inferred from the first MCP caller.
- Additional target principals need a separate trusted onboarding path. The current source does not establish whether the selected target/auth adapter can supply that reference or how the owner safely provisions and retrieves it. This must be resolved before claiming that `membership.grant` is operable for new principals.

No external identity provider is selected by this analysis. No public tool accepting raw issuer/subject, automatic unknown-principal registration, local ACL file, second identity database, separate identity service or second event ledger is justified.

## Explicit UNKNOWNs

- Which real target authentication adapter and verified claim representation will be configured for the Goal Memory deployment.
- The operator-approved source and configuration name for the initial owner's non-secret identity reference.
- The trusted, auditable way for an operator to onboard an additional target principal and retrieve its opaque `principal_ref` without accepting caller-supplied claims.
- The actual target identity resolver, principal row readback, database role/grants and authentication behavior under the serving identity.

These facts remain UNKNOWN; source interfaces and synthetic tests cannot establish them.

## Task disposition

- **GM-0525 is accepted for this bounded analysis.** The source-grounded answer is that no current production provisioning/lookup path exists; the security model fixes the required identity and fail-closed behavior, but the selected target adapter and additional-principal onboarding route are absent.
- Existing implementation owners remain **GM-0015** (production TokenVerifier/PrincipalResolver and target runtime composition) and **GM-0524** (canonical principals, initial owner/project bootstrap, memberships and receipts). Neither task is marked accepted by this artifact.
- A distinct architecture gap is registered as **GM-0549 [ARCHITECTURE]**: define a trusted operator/adapter-controlled onboarding path for additional principals, without caller-supplied identities or automatic unknown-subject creation. This must be accepted before its implementation is created. It is OPEN because the exact target adapter and preceding membership/runtime work are not accepted.
- No second principal registry, identity service, cache, database, queue or task register is introduced.

## Verification boundary

This is a source-grounded analysis artifact. No application code or SQL changed; no code test applies. The current-main file/tree reads are the evidence. No real token, identity provider, principal row, PostgreSQL connection, target role/grant, Kaggle operation, deployment or ChatGPT MCP connection was exercised. The final Goal remains incomplete (`goal_done=false`).
