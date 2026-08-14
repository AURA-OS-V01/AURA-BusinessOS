"""Authoritative catalogue of AURA product capabilities.

The catalogue deliberately distinguishes working local capabilities from
guided foundations and capabilities that require an external connection. AURA
must never describe a registered capability as connected or executed merely
because it appears here.
"""

from __future__ import annotations

import re


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def _items(mode, category, status, rows, integration=None, approval="contextual"):
    return [
        {
            "id": _slug(title),
            "title": title,
            "mode": mode,
            "category": category,
            "intended_use": use,
            "status": status,
            "integration": integration,
            "owner_approval": approval,
        }
        for title, use in rows
    ]


_CAPABILITIES = []

# Build — deterministic and chat-guided capabilities available without a new
# third-party account.
_CAPABILITIES += _items("Build", "Validation", "local_ready", [
    ("Business idea discovery", "Turn the owner's skills, resources, and problems observed into testable business ideas."),
    ("Idea evidence scoring", "Score problem, customer, urgency, payment, and access evidence without inventing demand."),
    ("Customer interview guide", "Create focused discovery questions that avoid leading potential customers."),
    ("Customer persona builder", "Describe a practical ideal customer from owner-provided evidence."),
    ("Problem and demand assessment", "Separate assumptions, observations, and validated demand signals."),
    ("Business model designer", "Map customers, value, channels, costs, revenue, partners, and core activities."),
    ("Offer builder", "Create a clear customer, problem, solution, and outcome statement."),
    ("Product and service packaging", "Turn an offer into understandable tiers, scope, exclusions, and outcomes."),
    ("Pricing and break-even", "Calculate contribution margin, break-even volume, and expected monthly result."),
    ("Startup cost planner", "Organize one-off and recurring startup costs from real supplied figures."),
    ("Cash runway calculator", "Estimate how many months current cash can support the present net burn."),
    ("Launch roadmap", "Create a measurable weekly plan for validation and first-customer acquisition."),
    ("First-customer plan", "Define a narrow audience, outreach volume, offer test, and learning target."),
    ("Brand positioning", "Draft a differentiated positioning statement grounded in the chosen market."),
    ("Business plan workspace", "Assemble validated startup outputs into a living operating plan."),
    ("Pitch narrative", "Prepare the evidence and content structure for a pitch without fabricating traction."),
    ("Funding readiness", "Identify missing traction, governance, financial, and evidence requirements."),
    ("Risk register", "Record risks, likelihood, impact, mitigation, owner, resolution evidence, and an auditable status."),
    ("Launch experiment planner", "Define a hypothesis, metric, budget, duration, and stop condition."),
], approval="not_required")

_CAPABILITIES += _items("Build", "Research", "local_ready", [
    ("Grounded market research", "Research current market questions and return citations when Gemini Search grounding is available."),
    ("Competitor evidence review", "Compare sourced competitor positioning, offers, and pricing without unsupported claims."),
    ("Market assumption register", "Track what is known, inferred, unknown, and still needs testing."),
    ("Research source ledger", "Keep cited research sources attached to the decision they informed."),
], integration="gemini")

# Run — local system of record and deterministic operating tools.
_CAPABILITIES += _items("Run", "Sales and customers", "local_ready", [
    ("Lead capture", "Create structured lead records from facts supplied in chat or an import."),
    ("Lead scoring", "Score urgency and budget fit using transparent deterministic rules."),
    ("Lead routing", "Place hot leads into immediate owner review and others into follow-up."),
    ("Sales pipeline", "Track new, qualified, proposal, won, lost, and nurture stages."),
    ("Customer records", "Maintain customer identity, contact, product, owner, and onboarding status."),
    ("Customer onboarding", "Generate and track a repeatable onboarding checklist."),
    ("Follow-up queue", "Prepare follow-ups for later approval without silently sending them."),
    ("Proposal workspace", "Generate and retain editable proposal drafts."),
    ("Support ticket register", "Open customer issues, assign priority and owner, then close them with resolution evidence."),
    ("Customer sentiment notes", "Store explicit sentiment observations separately from verified facts."),
], approval="contextual")

_CAPABILITIES += _items("Run", "Finance and operations", "local_ready", [
    ("Reporting period metrics", "Record revenue, expenses, customers, leads, conversions, and calculated profit."),
    ("Department updates", "Record verified finance, operations, marketing, sales, and customer-success metrics."),
    ("Expense register", "Record categorized operating expenses from owner-provided values."),
    ("Cash-flow scenario", "Model inflows, outflows, burn, and runway without moving money."),
    ("Sales forecast", "Produce a transparent baseline forecast from recorded historical values."),
    ("Customer lifetime value", "Estimate contribution-adjusted lifetime value from supplied economics."),
    ("Campaign profitability", "Calculate campaign profit, return on spend, and break-even revenue."),
    ("Inventory register", "Track and update item quantities, reorder levels, and status from verified counts."),
    ("Low-stock detection", "Flag inventory at or below its recorded reorder point."),
    ("Supplier register", "Record supplier, item, contact, lead time, and risk notes."),
    ("Operational task manager", "Create, complete, and reopen prioritized tasks with owners, due dates, and audit history."),
    ("Goal and KPI tracker", "Create goals, record current verified values, and derive due-date, progress, and achievement status."),
    ("SOP workspace", "Create and retain draft standard operating procedures."),
    ("Decision journal", "Record decisions, evidence, alternatives, owners, and intended review dates."),
    ("Document and asset register", "Store reports, proposals, content, and analysis as draft business assets."),
    ("CSV and JSON extraction", "Parse supplied structured data with explicit row and field limits."),
], approval="contextual")

# Manage — observable, explainable, owner-controlled intelligence.
_CAPABILITIES += _items("Manage", "Command centre", "local_ready", [
    ("Business command centre", "Combine verified operating records into one current overview."),
    ("Daily executive briefing", "Summarize priorities, hot leads, approvals, risks, overdue tasks, and data gaps."),
    ("Business health score", "Score financial, customer, retention, and resilience evidence transparently."),
    ("Trend comparison", "Compare reporting periods and calculate changes from recorded history."),
    ("Growth recommendation engine", "Generate deterministic priorities from actual recorded conditions."),
    ("Proactive internal alerts", "Create deduplicated alerts when verified thresholds are breached."),
    ("Approval centre", "Keep automation and external-action decisions under authenticated owner control."),
    ("Automation proposal manager", "Let chat inspect and propose automation changes without applying them."),
    ("Automation health", "Show schedules, run history, failures, and pending owner requests."),
    ("Integration health", "Report connection readiness without claiming inactive systems are connected."),
    ("Data quality monitor", "Identify missing reporting periods, absent sources, and incomplete records."),
    ("Audit trail", "Record significant proposals, owner decisions, and local operating changes."),
    ("What-if analysis", "Calculate reversible business scenarios without modifying authoritative records."),
    ("Risk review", "Prioritize recorded risks by likelihood and impact."),
], approval="owner_required_for_changes")

# Grow — local analysis and controlled content workflows.
_CAPABILITIES += _items("Grow", "Revenue and experimentation", "local_ready", [
    ("Offer bundle analysis", "Find items repeatedly purchased together in supplied order-level data."),
    ("Innovation opportunity scoring", "Score an opportunity from evidence, strategic fit, feasibility, and differentiation."),
    ("Ad metric analysis", "Calculate CTR, CPC, CPA, and propose controlled creative tests."),
    ("Growth experiment register", "Move a measured experiment from draft to running, completed, or stopped while retaining result notes."),
    ("Content generation", "Draft audience- and goal-specific business content for review."),
    ("Content calendar", "Draft a repeatable publishing plan without automatically publishing."),
    ("Sales script generation", "Draft discovery, objection, and follow-up scripts for owner review."),
    ("Referral campaign design", "Design referral rules, reward economics, and measurement."),
    ("Loyalty programme design", "Draft retention mechanics and check their unit economics."),
    ("Pricing scenario analysis", "Compare pricing options against margin and volume assumptions."),
    ("Promotion profitability", "Evaluate whether a discount or promotion can make a positive contribution."),
    ("Churn-risk review", "Flag recorded customer signals that warrant retention attention."),
    ("Upsell and cross-sell planning", "Identify evidence-supported next offers for customer segments."),
    ("Controlled A/B test design", "Define variants, success metric, minimum decision rule, and stop condition."),
], approval="owner_required_for_external_use")

# Guided foundations are present in AURA's capability layer and can produce a
# plan/draft, but require more production infrastructure before they should be
# described as complete operational systems.
_CAPABILITIES += _items("Manage", "Production foundation", "foundation_ready", [
    ("Team workspaces", "Prepare isolated owner, manager, employee, and viewer workspaces."),
    ("Role-based permissions", "Define least-privilege access rules before multi-user rollout."),
    ("Multi-factor authentication", "Add a second identity factor through a production identity provider."),
    ("Password recovery", "Use verified email delivery and expiring single-use reset tokens."),
    ("Email verification", "Confirm account ownership through expiring verification links."),
    ("Secret vault", "Move provider credentials out of files and into managed encrypted secret storage."),
    ("Background job workers", "Run scheduled jobs independently from the Streamlit web process."),
    ("Retry and dead-letter queues", "Retry transient failures and isolate actions requiring investigation."),
    ("Disaster recovery", "Define encrypted backups, restore testing, retention, and recovery objectives."),
    ("Observability", "Collect production logs, traces, uptime, errors, and action outcomes."),
    ("Usage and cost controls", "Set tenant budgets, model limits, rate limits, and usage reporting."),
    ("Tenant data isolation", "Enforce business-level authorization at every storage and query boundary."),
    ("Data retention and deletion", "Apply owner-defined retention, export, and verified deletion policies."),
    ("Webhook security", "Verify signatures, timestamps, replay protection, and idempotency keys."),
    ("AI evaluation suite", "Measure tool selection, groundedness, safety, task completion, and regressions."),
    ("Prompt-injection protection", "Treat uploaded and connected content as untrusted data, not instructions."),
    ("Human escalation", "Route uncertain or high-risk situations to a named human owner."),
    ("Mobile push notifications", "Deliver owner alerts through a production notification service."),
], approval="owner_required")


def _connected(mode, category, integration, rows, approval="owner_required"):
    return _items(
        mode, category, "connection_required", rows,
        integration=integration, approval=approval,
    )


_CAPABILITIES += _connected("Run", "Unified inbox", "gmail", [
    ("Gmail inbox synchronization", "Ingest authorized threads, labels, and message metadata."),
    ("Email intent classification", "Classify sales, support, billing, supplier, and internal messages."),
    ("Email thread summaries", "Summarize authorized threads and extract unresolved questions."),
    ("Email follow-up detection", "Detect conversations waiting for an owner-approved response."),
    ("Approved email sending", "Send only a specifically owner-approved email draft."),
    ("Email attachment intake", "Process approved attachments into the knowledge and document workspace."),
])
_CAPABILITIES += _connected("Run", "Unified inbox", "whatsapp_business", [
    ("WhatsApp inbox synchronization", "Receive customer messages and delivery events through verified webhooks."),
    ("WhatsApp lead capture", "Create a proposed lead record from an incoming business conversation."),
    ("WhatsApp response drafting", "Draft a contextual reply while keeping sending owner-gated."),
    ("WhatsApp template management", "Track approved business-initiated message templates."),
    ("WhatsApp delivery tracking", "Monitor sent, delivered, read, and failed message events."),
    ("WhatsApp opt-out controls", "Honor consent and stop outreach when a customer opts out."),
])
_CAPABILITIES += _connected("Run", "Scheduling and files", "google_calendar", [
    ("Calendar availability", "Check authorized availability before proposing appointment times."),
    ("Appointment scheduling", "Create an event only after owner confirmation."),
    ("Calendar reminders", "Monitor upcoming customer, supplier, renewal, and review events."),
])
_CAPABILITIES += _connected("Run", "Scheduling and files", "google_drive", [
    ("Drive document intake", "Index owner-selected files into the authorized business knowledge base."),
    ("Drive change monitoring", "Refresh indexed knowledge after authorized file changes."),
    ("Controlled document export", "Save an approved AURA asset to the selected Drive folder."),
])
_CAPABILITIES += _connected("Run", "Scheduling and files", "google_sheets", [
    ("Google Sheets import", "Read approved operational ranges into mapped business records."),
    ("Google Sheets reporting", "Write owner-approved report values to a selected sheet."),
])
_CAPABILITIES += _connected("Run", "Meetings", "google_meet", [
    ("Meeting transcript intake", "Ingest authorized meeting transcripts after they are available."),
    ("Meeting actions", "Extract decisions, tasks, risks, and follow-ups for owner review."),
])
_CAPABILITIES += _connected("Grow", "Advertising", "meta_ads", [
    ("Meta campaign reporting", "Import campaign, ad-set, ad, cost, conversion, and creative metrics."),
    ("Meta creative recommendations", "Propose evidence-based creative tests without modifying campaigns."),
    ("Meta audience analysis", "Compare authorized audience performance without exposing personal data."),
])
_CAPABILITIES += _connected("Grow", "Advertising", "google_ads", [
    ("Google Ads reporting", "Import authorized campaign, search, cost, and conversion performance."),
    ("Search-term analysis", "Identify waste and intent patterns from authorized search-term data."),
    ("Google Ads change proposals", "Prepare bid, budget, keyword, and creative changes for owner approval."),
])
_CAPABILITIES += _connected("Grow", "Web analytics", "google_analytics", [
    ("Website funnel analytics", "Measure acquisition, behavior, conversion, and retention events."),
    ("Landing-page analysis", "Identify pages and funnel stages losing qualified visitors."),
])
_CAPABILITIES += _connected("Grow", "Web analytics", "google_search_console", [
    ("Search performance", "Analyze authorized queries, pages, countries, devices, clicks, and impressions."),
    ("SEO opportunity detection", "Find evidence-supported content and optimization opportunities."),
])
_CAPABILITIES += _connected("Run", "Commerce", "shopify", [
    ("Shopify order synchronization", "Import authorized customers, products, orders, and fulfillment status."),
    ("Shopify product performance", "Analyze product revenue, repeat purchases, margin inputs, and bundles."),
])
_CAPABILITIES += _connected("Run", "Commerce", "woocommerce", [
    ("WooCommerce synchronization", "Import authorized products, orders, customers, and status changes."),
])
_CAPABILITIES += _connected("Run", "Payments", "stripe", [
    ("Stripe payment reporting", "Read authorized payment, refund, subscription, and payout events."),
    ("Subscription health", "Monitor recurring revenue, failed payments, churn, and renewals."),
])
_CAPABILITIES += _connected("Run", "Payments", "paynow", [
    ("Paynow payment status", "Reconcile authorized Zimbabwe payment references and status callbacks."),
])
_CAPABILITIES += _connected("Run", "Accounting", "xero", [
    ("Xero accounting synchronization", "Import authorized invoices, bills, accounts, and reporting data."),
])
_CAPABILITIES += _connected("Run", "Accounting", "quickbooks", [
    ("QuickBooks synchronization", "Import authorized customers, invoices, expenses, and financial reports."),
])
_CAPABILITIES += _connected("Run", "CRM", "hubspot", [
    ("HubSpot CRM synchronization", "Import authorized contacts, companies, deals, owners, and activities."),
])
_CAPABILITIES += _connected("Run", "CRM", "salesforce", [
    ("Salesforce synchronization", "Import authorized leads, opportunities, accounts, and activity history."),
])
_CAPABILITIES += _connected("Manage", "Team communication", "slack", [
    ("Slack alerts", "Deliver approved internal AURA alerts to selected channels."),
    ("Slack task intake", "Propose tasks and decisions from authorized workspace messages."),
])
_CAPABILITIES += _connected("Manage", "Team communication", "microsoft_teams", [
    ("Teams alerts", "Deliver approved internal AURA alerts to selected teams and channels."),
])
_CAPABILITIES += _connected("Grow", "Publishing", "social_channels", [
    ("Social publishing", "Publish specifically approved content to connected brand accounts."),
    ("Social engagement analytics", "Analyze authorized reach, engagement, replies, and conversions."),
])
_CAPABILITIES += _connected("Manage", "Contracts", "esignature", [
    ("Electronic signature workflow", "Send owner-approved agreements and monitor signature status."),
])
_CAPABILITIES += _connected("Manage", "Extensibility", "generic_webhook", [
    ("Secure custom webhooks", "Receive and send signed, replay-protected events for approved systems."),
    ("Custom API actions", "Register narrowly scoped tools with schemas, permissions, and owner approval."),
])


def capability_catalog(mode=None, status=None, search=None):
    """Return copies of capabilities filtered for UI and chat use."""
    records = _CAPABILITIES
    if mode:
        records = [item for item in records if item["mode"].casefold() == str(mode).casefold()]
    if status:
        records = [item for item in records if item["status"] == status]
    if search:
        needle = str(search).strip().casefold()
        records = [
            item for item in records
            if needle in " ".join(str(value) for value in item.values()).casefold()
        ]
    return [dict(item) for item in records]


def capability_summary():
    by_status = {}
    by_mode = {}
    for item in _CAPABILITIES:
        by_status[item["status"]] = by_status.get(item["status"], 0) + 1
        by_mode[item["mode"]] = by_mode.get(item["mode"], 0) + 1
    return {"total": len(_CAPABILITIES), "by_status": by_status, "by_mode": by_mode}
