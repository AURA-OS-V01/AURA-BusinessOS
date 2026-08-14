# AURA Business OS

AURA is a Streamlit business operating system with authenticated user
profiles, persistent conversations, personal and business memory, and a Gemini
business assistant.

This archive is the owner-testing checkpoint. See
`docs/PRODUCTION_READINESS.md` before treating it as a public multi-user
platform.

## Start the app

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Keep `GEMINI_API_KEY` in your local `.env`; secrets are intentionally not part
of the source archive.

## Sign-in and guided setup

AURA always opens on the login page. New users can select the text-style
**Create an account** action, then complete a resumable setup for their name,
Start/Run a Business workspace, Personal Intelligence preference, business
context, and connection readiness. **Remember me** uses an opaque browser token
that is validated by AURA's expiring, revocable server-side session store.
Explicit logout revokes the session and clears the remembered browser token.

## Start a Business workspace

Users who choose **Start a Business** work primarily through AURA chat. AURA
can call and persist the following tools without sending the user to forms:

- a start-run-grow roadmap;
- an evidence-based Idea Validator and customer interview guide;
- an Offer Builder;
- a Pricing Calculator with margin and break-even calculations; and
- a measurable Launch Planner.

Saved tool outputs become context for AURA's assistant and remain visible in
the Startup Hub.

## Automations

AURA chat can inspect approved automations and propose creates, edits, pauses,
resumes, or deletions. A proposal never changes runtime state. An authenticated
owner must approve or reject each exact request on the **Automations** page;
chat has no approval tool and cannot approve its own proposal. Approved daily
and weekly schedules are stored in UTC. Due jobs run when the AURA runtime is
active. A production deployment should run the due-job entry point from a
separate always-on worker.

## Build, Run, Manage, Grow

The Business OS page groups AURA's operating layer into four modes:

- **Build:** idea validation, evidence gathering, live grounded market research,
  offer design, pricing maths, and launch planning.
- **Run:** verified finance, operations, marketing, sales, and customer-success
  updates stored in the business data layer.
- **Manage:** chat and voice answers derived from recorded data, with changes
  and external actions gated by owner approval.
- **Grow:** deterministic recommendations, deduplicated proactive alerts,
  order-level bundle analysis, and evidence-scored innovation analysis.

The searchable **Capabilities** page currently registers 145 capabilities:
77 local/data-driven capabilities, 18 guided production foundations, and 50
external capabilities that remain connection-locked. Registration never means
that an external system is connected or that a foundation is production-ready.

The local command centre adds persistent goals, tasks, business knowledge,
risks, decisions, inventory, suppliers, support tickets, expenses, growth
experiments, an audit trail, a daily executive briefing, cash-runway maths,
customer lifetime value, campaign profitability, and transparent baseline
sales forecasting.

The **Command Centre** page now makes those records directly usable: owners can
create and update goals, complete or reopen tasks, adjust verified stock,
resolve risks, close support tickets, record decisions and expenses, manage
growth experiments, inspect the audit trail, and download a command-centre
snapshot. AURA can perform the same local state changes only when the owner
explicitly supplies or confirms the new fact.

The **Settings** page now persists response detail, currency, timezone, startup
view, business context, and Personal Intelligence preferences. It also exposes
memory visibility, a clean workspace export, and current-device or all-device
session revocation.

Live market research uses Gemini's Google Search grounding tool and requires a
valid `GEMINI_API_KEY`. Set `GEMINI_RESEARCH_MODEL` if the default Gemini model
in your account does not support Search grounding. AURA labels responses with
no returned grounding sources as analysis rather than verified research.

Local semantic memory uses AURA's deterministic private embedding baseline, so
first-run storage and retrieval do not require an ONNX model download or send
memory text to a third party. A stronger production embedding function can be
injected later without changing the memory-store interface.

## Chat-native operations and channels

AURA chat can route leads, queue follow-ups, create content and proposals,
analyse supplied ad metrics, save reports, extract CSV/JSON, create customer
onboarding checklists, inspect integrations, and create alert rules. Recorded
voice messages are transcribed by Gemini from the microphone embedded inside
the chat composer. When Voice Coach is enabled, AURA attempts spoken replies
without adding a visible playback control.

The small top-right help icon combines the guide and guided chat. Tool and
dashboard actions submit hidden internal prompts: users see AURA's response and
next step, not the machine instruction. AURA uses saved context, asks one
missing question at a time, completes work through its tools, and only falls
back to step-by-step setup when credentials or user consent are required. The
Dashboard uses persisted, verified
data only and covers business performance, leads, customers, approvals,
automations, integrations, alerts, assets, onboarding, roadmap progress, AURA's
recommended next action, and recent activity.

If a browser denies direct microphone capture, the same chat composer accepts
WAV, MP3, AAC, OGG, FLAC, or M4A voice-note uploads as a fallback. Browser
permission cannot be bypassed by application code.

## External connections are inactive

The **Connections** page registers every planned provider and includes a
downloadable setup checklist. All external connectors are intentionally locked
in this release—even if credential-looking environment variables are present.
AURA may explain requirements and prepare local drafts, but it cannot read,
send, publish, charge, synchronize, or modify an external account.

Before activation, each provider needs encrypted secret storage,
least-privilege OAuth scopes, tenant isolation, verified webhook signatures,
idempotency controls, audit logging, retries, sandbox tests, and explicit owner
authorization. See `docs/EXTERNAL_CONNECTIONS_CHECKLIST.md`.

Queued external messages require an owner decision in the Automations/Approval
screen, but an approval still cannot deliver while its provider is inactive.
Ad recommendations analyse supplied metrics only and never modify an ad account.

## Test

```bash
python3 -m pytest -q
```

Clean source archives must exclude all runtime contents under
`aura_platform`, including accounts, sessions, conversations, memories, vector
stores, operations, command-centre records, automations, and approvals.
