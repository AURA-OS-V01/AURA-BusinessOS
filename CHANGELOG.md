# Changelog

## 2026-08-14 — Product organization and owner workflow pass

### Added

- A full Command Centre for owner briefings, goals, tasks, inventory,
  suppliers, support, knowledge, decisions, risks, expenses, runway checks,
  experiments, and activity history.
- Owner-confirmed state-change tools for goal progress, task completion and
  reopening, risk resolution, stock updates, ticket closure, and experiment
  status.
- Functional settings for profile, business context, response detail,
  currency, timezone, start view, Personal Intelligence, workspace export, and
  session revocation.
- Contextual Home quick actions whose internal tool instructions stay hidden.
- A shared responsive visual system and cleaner login/account setup surface.
- Deterministic private local embeddings, removing the first-run model download
  dependency from memory.
- A production-readiness document with the durable migration path.

### Improved

- Account files are written atomically and protected with owner-only file
  permissions where supported.
- User profiles are written atomically.
- Email addresses are validated and normalized before account creation.
- AURA now receives saved response, currency, and timezone preferences as user
  context.
- External integrations remain visibly inactive even when configuration values
  are present.
- Runtime account, session, conversation, memory, and operating data paths are
  now excluded from source control and clean release archives.
- Deprecated embedded-HTML calls were replaced with the current Streamlit API.

