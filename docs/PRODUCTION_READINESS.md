# AURA production readiness

This checkpoint is a strong single-instance product prototype. It is suitable
for owner testing and controlled demonstrations. It is **not yet suitable for a
public multi-user launch**.

## What is real in this checkpoint

- Account passwords use salted PBKDF2 hashing.
- Browser sessions are opaque, expiring, server-validated, and revocable.
- Business and personal memory are isolated and can work without downloading
  an embedding model or sending memory text to another service.
- Conversations, startup work, operations, automations, approvals, and command
  centre records persist locally.
- Command Centre goals, tasks, risks, stock, support, expenses, decisions,
  experiments, and audit events are functional.
- AURA can create and update local operating records when the owner explicitly
  provides or confirms the state change.
- Automation mutations and external actions remain owner-gated.
- Every external provider is activation-locked in this release.

## What would fail under a real public launch

1. **File-backed storage:** concurrent server processes can race, local disk is
   not a durable tenant database, and horizontal scaling would create divergent
   copies of state.
2. **Streamlit application runtime:** it is useful for product testing, but the
   current synchronous script rerun model is not the final architecture for a
   consumer-grade web application.
3. **Background work:** scheduled automations only run while an AURA runtime is
   active. Production requires an independent worker and durable queue.
4. **Identity lifecycle:** email verification, password recovery, MFA, login
   throttling, suspicious-session detection, and administrator controls are not
   complete.
5. **Secrets and connections:** production OAuth, encrypted secret storage,
   webhook verification, idempotency, retries, and provider sandbox tests do not
   exist yet. Environment variables must not be treated as activation.
6. **Operations:** there is no full backup/restore system, uptime monitoring,
   centralized logs, alerting, incident process, or tested disaster recovery.
7. **Governance:** public terms, privacy policy, retention policy, consent flows,
   and verified account deletion need to be completed before accepting users.

## Recommended production architecture

| Layer | Production target | Why |
| --- | --- | --- |
| Web product | React/Next.js responsive frontend | Stable navigation, accessibility, mobile UX, and independent UI releases |
| Application API | FastAPI service | Typed business endpoints, authorization boundaries, and reusable mobile/web clients |
| Primary data | Managed PostgreSQL | Transactions, migrations, backups, tenant constraints, and concurrency |
| Semantic memory | pgvector or managed vector service | One governed data plane with controlled embedding migration |
| Queue and cache | Redis-compatible queue plus worker | Durable automations, retries, rate limits, and scheduled work |
| Files | Private object storage | Documents, imports, exports, and signed access controls |
| Identity | Managed identity provider or hardened in-house service | Verification, recovery, MFA, and session risk controls |
| Secrets | Managed encrypted secret store | Provider tokens never stored in source or ordinary database fields |
| Observability | Central logs, error tracking, metrics, and uptime checks | Detect failures before customers report them |

## Fastest durable path from here

1. Freeze the current local data contracts and add versioned migrations.
2. Put PostgreSQL repositories behind the existing store interfaces.
3. Expose authenticated API endpoints for the dashboard, command centre,
   conversations, memory, approvals, and settings.
4. Connect the browser-based AURA frontend to those endpoints while keeping the
   Streamlit app as an internal development/admin surface.
5. Add production identity, rate limiting, audit retention, backup restore
   tests, and observability.
6. Activate one external provider at a time in a sandbox, starting with the
   highest-value workflow. Do not activate all planned providers at once.
7. Run a small owner-only pilot, then a limited customer beta, before a public
   launch.

## Source archive rule

Source checkpoints must exclude `aura_platform` account records, sessions,
conversations, memories, vector databases, operating records, and approval
queues. Those are runtime data, not source code. The repository `.gitignore`
lists the protected paths; release packaging must enforce the same exclusions.

