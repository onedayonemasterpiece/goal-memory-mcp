# Trusted principal onboarding contract — GM-0549

**Date:** 2026-12-30  
**Task:** GM-0549; parent GM-0525 trusted-principal provisioning analysis  
**Decision:** accepted architecture boundary; provider-specific implementation remains gated by the UNKNOWNs below  
**Canonical baseline:** `main` at `5539a064edbeb7e3c429cb6692366d48bec36181`

## 1. Decision

Additional Goal Memory principals may be provisioned only through a **trusted, operator-initiated path bound to the selected production identity adapter**. That adapter must independently establish the target identity from the authoritative identity provider. The path is not a public MCP tool and is not part of ordinary request authentication.

Keep three distinct operations:

1. **Authenticate and resolve a caller.** The configured MCP SDK `TokenVerifier` verifies the access token. The existing `PrincipalResolver.resolve_principal(AccessToken)` then performs a read-only lookup of the verified `(issuer, subject)` pair in Goal Memory's canonical `principals` relation and returns its opaque `principal_ref`. It never inserts a row.
2. **Provision a target principal.** An already authenticated and authorized tenant owner initiates provisioning through the trusted operator/selected-adapter control path. Only identity data independently verified by the selected provider adapter may enter the Goal Memory write transaction. Raw issuer/subject values typed into an MCP request or copied from unverified prose are not proof.
3. **Grant access.** After provisioning commits and returns the opaque reference through an authorized readback, the tenant owner separately invokes the existing `membership.grant`. Principal existence alone does not grant tenant or project membership.

The repository does not identify a production identity provider, its administrative interface, the operator control channel or the target-account proof mechanism. This document fixes the trust boundary and required semantics; it does not pretend those interfaces have been selected or exercised.

## 2. Actor and target identity proof

The initiating actor must come from the existing trusted MCP/runtime authentication context and be authorized as an active `tenant_owner` for the tenant derived from the exact selected project. A `project_id` is a scope selector, never authority. If the provisioning channel cannot preserve and verify that actor and project scope, it must not write a principal.

Separately, the selected identity adapter must prove that the target identity is controlled/recognized by the configured issuer. Evidence must come from the provider's authenticated administrative interface or a provider-verified invitation/enrollment result. A typed external identifier may only select a target inside that trusted provider interface; it is not itself proof. The adapter returns the exact issuer and stable subject that the production `TokenVerifier` will later validate.

Do not infer identity from email, display name, mutable username, role label, an MCP request field or the presence of a token-shaped string. Do not lowercase, case-fold or otherwise normalize issuer/subject unless the selected provider's documented identity contract requires it. The stored pair must be compatible with the values returned by the verified runtime adapter.

If the provider cannot establish the target identity, or the operator path cannot establish who authorized the request, provisioning fails closed before any Goal Memory write. No local allowlist, manually typed claim, first-caller enrollment or guessed provider API is a fallback.

## 3. Canonical record and reference

The canonical `principals` relation belongs in the existing Goal Memory-owned PostgreSQL database; GM-0524 owns its schema and persistence. A principal represents one stable identity pair `(issuer, subject)`. Tenant/project access remains in separate membership records.

- Goal Memory generates `principal_ref` server-side as an opaque, stable identifier. It is not derived from email, subject, username or caller-controlled input.
- The identity pair and opaque reference are each unique. Repeating provisioning for the same verified pair resolves to the same existing reference; it never creates a second principal or silently rebinds a reference.
- The identity binding is immutable. A changed issuer/subject is a different identity, not an update to an existing principal.
- Store no bearer/refresh token, cookie, secret, credential or unnecessary provider profile data in the principal record.
- Record provisioning authority and provenance using existing canonical event/source-reference fields. Do not add a separate audit ledger or duplicate identity store.

The initial tenant owner is a separate bootstrap concern: GM-0524's trusted first-owner bootstrap binds the operator-configured owner identity and creates the initial tenant, project, owner membership and bootstrap receipt atomically. Additional-principal onboarding must not infer or replace that owner, or enroll whichever user happens to make the first MCP request.

## 4. Transaction, idempotency and replay

Provisioning creates only the global principal identity record; it does **not** create or revise a tenant membership. The target gets no access until the distinct owner-authorized `membership.grant` succeeds.

Reuse the existing GM-0112 mutation envelope and the single append-only `domain_events` ledger in the same Goal Memory PostgreSQL transaction:

1. Resolve and authorize the initiating tenant owner against the exact project anchor; derive its tenant from the canonical project relation.
2. Verify target identity through the selected trusted provider adapter before attempting the database mutation.
3. Insert the verified identity with a server-generated `principal_ref`, protected by uniqueness on both the identity pair and reference.
4. Append the corresponding `domain_events` receipt with authenticated actor, target reference, project scope, source/provenance reference, request digest, idempotency key and database/writer generation using the existing receipt contract.
5. Commit before returning the principal reference or receipt to the initiating owner.

Use the existing project-scoped idempotency namespace. Do not introduce global idempotency or a second receipt store. Same project + same key + same semantic digest replays the original receipt/reference. Same key + different digest returns `IDEMPOTENCY_CONFLICT` without changing the prior record. A duplicate verified identity under another key resolves to the one existing reference only in an authorized response; it does not create another principal or a second receipt format.

A pre-commit error rolls back the principal and event together; retry the same intent with the same key. If the connection is lost around commit, reconcile only against the original key in `domain_events` on the same database generation. Never create a new identity/reference or idempotency key to guess the outcome.

The exact project anchor, actor binding, event shape and SQL constraints are implementation details for GM-0524, but they must remain inside this accepted common transaction contract. If the trusted provisioning path cannot provide the verified owner actor and exact project anchor, it is not an alternate write path.

## 5. Safe delivery of `principal_ref`

Return `principal_ref` only after the canonical transaction is known committed, to the initiating authenticated tenant owner through the same controlled provisioning interaction/readback. Return the reference and the existing domain-event receipt/correlation fields; never return bearer credentials or raw provider tokens.

Do not publish principal references in general bootstrap output, public logs, unscoped memory, model prompts, broad membership searches or unauthenticated diagnostics. The reference is an opaque locator, not a credential, but disclosure remains scope-sensitive because it enables a subsequent membership request.

The exact owner-facing provisioning channel and its authentication/authorization proof remain **UNKNOWN** until the real target adapter and deployment control surface are identified. This contract does not invent a new MCP tool, CLI, web console, callback service or manual file channel. Until the readback path is proven, do not claim that a tenant owner can onboard another user.

## 6. Failure and duplicate behavior

| Condition | Required outcome |
|---|---|
| Token is absent/invalid or fails configured issuer/resource verification | Existing authentication failure; do not resolve or create a principal. |
| Verified caller identity has no canonical principal row | Fail closed as unknown/unauthenticated; `PrincipalResolver` performs no insert. |
| Provider cannot verify the target, is unavailable, or returns an identity outside the configured trust boundary | No principal or event write; preserve the exact adapter UNKNOWN. |
| Initiating actor is not an active tenant owner for the exact project-derived tenant | Deny without revealing target principal or other tenant data. |
| Same verified identity is already provisioned | Reuse the one existing reference only in an authorized response; never create a second row. |
| Same idempotency key is reused for different semantic identity/provisioning input | `IDEMPOTENCY_CONFLICT`; no mutation. |
| Transaction fails before commit | Roll back principal and event together; retry only with the same request key. |
| Commit outcome is ambiguous | Reconcile by the original key against `domain_events`; do not issue a second key. |
| Owner attempts membership grant before a principal exists | Existing GM-0523 non-disclosing `NOT_FOUND`; no implicit onboarding. |
| Principal is provisioned but no membership is granted | Principal remains unprivileged; no tenant/project access is implied. |

## 7. Existing ownership and constraints

| Concern | Existing owner | Required boundary |
|---|---|---|
| Configured issuer/resource, concrete production `TokenVerifier`, trusted `PrincipalResolver`, target auth adapter and runtime composition | GM-0015 | Inspect and prove the actual target provider/auth interface; current code has injected protocols, not a concrete production resolver. |
| Principal persistence, first-owner/initial-project bootstrap, provisioning transaction, membership tables/tools and event readback | GM-0524 | One Goal Memory PostgreSQL schema and the existing `domain_events` ledger; no second identity database. |
| Serving-role privileges and narrow runtime-attestation accessor | GM-0206 | Verify target roles/functions/grants; do not grant broad `pg_read_all_settings` or `pg_monitor` to serving logins. |
| Runtime/auth/reconnect and live-target integration tests | GM-0016 | Fake adapters prove local logic only; target proof uses real provider identity and Goal Memory PostgreSQL. |
| Security regressions: unknown principal, forged identity, tenant isolation, duplicate/lost ACK, redaction | GM-0507 | Denial must cause no persisted principal, membership or event side effect. |

Implementation must extend the existing trusted runtime/adapter and Goal Memory transaction ports when their concrete production interfaces are known. Do not add an identity service, local ACL, second database, generic identity lookup API, public principal-creation tool, new event ledger, queue, worker or separate provisioning daemon.

## 8. Source pins and explicit UNKNOWNs

The following sources were read from canonical `main` at `5539a064edbeb7e3c429cb6692366d48bec36181`:

| Source | Git blob | Relevant evidence |
|---|---|---|
| `src/goal_memory_mcp/runtime.py` | `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Defines `AuthenticatedPrincipal`, `PrincipalResolver.resolve_principal(AccessToken)` and injected `RuntimeAdapters`; no concrete resolver or provisioning implementation. |
| `src/goal_memory_mcp/config.py` | `ac7fd5e6350ec7b14777121574d12805d4758c50` | Configures auth issuer/audience and target/database generations; no owner identity reference or operator provisioning path. |
| `docs/design/security-model.md` | `77f80a6ecd40b962a763973c38880fe2933a16f0` | Requires verified `(issuer, subject)`, existing-principal lookup, per-request membership and owner-only authority; unknown identities are not created by requests. |
| `docs/design/access-control-tool-contract.md` | `dfc749f4ea1571c32e982d3d84170bb32d35721d` | `membership.grant` accepts an opaque reference to an already provisioned principal; onboarding is separate. |
| `docs/design/control-tool-contract.md` | `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` | Existing project-scoped `domain_events` receipt, replay/conflict, transaction and trusted-actor semantics. |
| `docs/research/trusted-principal-provisioning.md` | `e0b62afa5729bc0ab7e948ce51ae520016b2bd30` | GM-0525 source audit: no concrete target resolver, owner binding or additional-principal path. |
| `docs/research/tenant-first-project-provisioning.md` | `9f9cd676cf9f4490945cb018626beb66723b7df7` | GM-0526 puts initial project context in trusted owner bootstrap, preserving project-scoped receipts. |
| `docs/design/mcp-bootstrap-contract.md` | `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | Bootstrap is an authorized bounded read, not an enrollment path. |
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | `fa1abd618f60ba45302d9cef6946815a741a9892` | Normative architecture fixes Goal Memory-owned identity/persistence; it does not select an identity provider for this path. |

Unresolved and intentionally not guessed:

- Production identity provider, issuer and stable subject semantics.
- Concrete production `TokenVerifier`/`PrincipalResolver` and verified token-to-principal lookup.
- Provider administrative API, verified invitation or other authoritative target-identity proof.
- Authenticated operator/tenant-owner provisioning surface and actor-preservation mechanism.
- Safe owner-facing delivery/readback channel for `principal_ref`.
- Actual target PostgreSQL principal schema, grants, function ownership and event readback; not live-proven.
- Any real identity-provider, PostgreSQL, Kaggle or deployment operation/receipt.

These UNKNOWNs are release boundaries, not reasons to substitute email matching, self-registration, caller assertions or a second identity service.

## 9. Acceptance and task disposition

GM-0549 is accepted for this bounded architecture decision: it defines the compatible trust boundary, separates authentication/provisioning/membership, reuses the already accepted Goal Memory persistence and receipt mechanisms, and records the exact source/adapter facts that remain UNKNOWN. It does **not** claim a production onboarding implementation.

No new implementation child is created here. GM-0015, GM-0524 and GM-0206 already own concrete auth/adapter composition, canonical principal/receipt transactions and target grants; GM-0016 and GM-0507 own integration/security tests. Creating another implementation packet now would duplicate those owners and invent an adapter before one is verified. Revisit decomposition after GM-0015 identifies the real target adapter and GM-0206 establishes actual target-role capability.

**Verification boundary:** documentation-only; no code test applies. No identity-provider call, live PostgreSQL, Kaggle operation, MCP deployment, target membership mutation or owner connection was executed. Overall Goal remains incomplete (`goal_done=false`).
