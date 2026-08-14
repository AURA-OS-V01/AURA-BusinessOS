"""Streamlit pages for users who selected Start a Business."""

from __future__ import annotations

import html
import json
from typing import Mapping

import streamlit as st

from core.automation import (
    AutomationApprovalManager,
    AutomationChangeRequestStore,
    AutomationStore,
)
from core.operations import OperationsHub
from core.platform import (
    IntegrationRegistry,
    capability_catalog,
    capability_summary,
)
from core.business.command_center import BusinessCommandCenter
from core.ui.command_centre import render_command_centre as _render_command_centre
from core.ui.product_design import render_page_intro
from core.ui.settings_page import render_settings as _render_settings

from core.business.startup_toolkit import (
    build_customer_interview_questions,
    build_launch_plan,
    build_offer_statement,
    build_startup_roadmap,
    calculate_unit_economics,
    calculate_validation_score,
    get_startup_tools,
    recommended_tool_slug,
    roadmap_progress,
)


STARTUP_NAVIGATION_PAGES = (
    "Home",
    "Dashboard",
    "Command Centre",
    "Business OS",
    "Capabilities",
    "Startup Hub",
    "Automations",
    "Connections",
    "Settings",
)


def startup_navigation_pages() -> list[str]:
    return list(STARTUP_NAVIGATION_PAGES)


def render_startup_page(page, profile, profile_store) -> bool:
    """Render a startup tool page and return whether the page was handled."""

    renderers = {
        "Business OS": _render_business_os,
        "Startup Hub": _render_startup_hub,
        "Dashboard": _render_dashboard,
        "Command Centre": _render_command_centre,
        "Capabilities": _render_capabilities,
        "Idea Validator": _render_idea_validator,
        "Offer Builder": _render_offer_builder,
        "Pricing Calculator": _render_pricing_calculator,
        "Launch Planner": _render_launch_planner,
        "Automations": _render_automations,
        "Connections": _render_connections,
        "Settings": _render_settings,
    }
    renderer = renderers.get(page)
    if renderer is None:
        return False

    _render_startup_css()
    renderer(profile, profile_store)
    return True


def _render_startup_css():
    st.markdown(
        """
<style>
.aura-tool-kicker {
    color: #9da9ff;
    font-size: .78rem;
    font-weight: 650;
    letter-spacing: .08em;
    text-transform: uppercase;
}
.aura-tool-note {
    color: rgba(255, 255, 255, .62);
    font-size: .92rem;
    line-height: 1.55;
}
.aura-saved-output {
    border: 1px solid rgba(255, 255, 255, .09);
    border-radius: 16px;
    padding: 16px 18px;
    background: rgba(255, 255, 255, .025);
}
</style>
""",
        unsafe_allow_html=True,
    )


def _workspace(profile) -> dict:
    context = getattr(profile, "onboarding_context", {}) or {}
    workspace = context.get("startup_workspace", {})
    return dict(workspace) if isinstance(workspace, Mapping) else {}


def _save_workspace_section(profile, profile_store, section: str, value: object):
    context = dict(getattr(profile, "onboarding_context", {}) or {})
    workspace = _workspace(profile)
    workspace[section] = value
    context["startup_workspace"] = workspace
    profile.onboarding_context = context
    profile_store.save(profile)


def _open_page(page: str, suggestion: str = None):
    if suggestion:
        st.session_state.aura_pending_prompt = suggestion
    st.session_state.app_page = page
    st.session_state.aura_primary_navigation = page


def _render_business_os(profile, profile_store):
    del profile_store
    business_id = f"{profile.user_id}_business_01"
    operations = OperationsHub().dashboard(business_id)
    requests = AutomationChangeRequestStore().list(business_id, status="pending")
    capabilities = capability_summary()
    command = BusinessCommandCenter().dashboard(business_id)

    render_page_intro(
        "Operating system",
        "AURA Business OS",
        "Build, run, manage, and grow from verified business information. "
        "AURA proposes controlled actions; the owner remains the authority.",
    )
    modes = (
        (
            "BUILD", "Build up the business",
            "Clarify the idea, run live grounded market research, validate evidence, cost the offer, and assemble the launch plan.",
            "Build my business",
            "[AURA GUIDED ACTION: BUILD MODE] Help me build this business from its current stage. Start with what you already know, use live grounded market research for current external claims, then guide validation, costing, and launch planning one step at a time.",
        ),
        (
            "RUN", "Run with department intelligence",
            "Record real finance, operations, marketing, sales, and customer-success numbers and use them in reporting.",
            "Record a department update",
            "[AURA GUIDED ACTION: RUN MODE] Help me record a real department update. Ask which department and reporting period, collect only actual numbers I provide, then save the verified update.",
        ),
        (
            "MANAGE", "Manage from real data",
            "Use chat or voice to answer from authoritative records, identify gaps, and propose controlled actions without self-approval.",
            "Review my business",
            "[AURA GUIDED ACTION: MANAGE MODE] Review my authoritative business dashboard, department updates, approvals, and automations. Separate facts from recommendations and propose the highest-priority next action without executing owner-gated changes.",
        ),
        (
            "GROW", "Grow with evidence",
            "Generate deterministic recommendations, proactive alerts, offer-bundle analysis, ad analysis, and innovation scoring.",
            "Find growth opportunities",
            "[AURA GUIDED ACTION: GROW MODE] Use my recorded performance and operating data to identify growth priorities. Evaluate proactive alerts and recommend whether bundle, ad, or innovation analysis is supported by the evidence.",
        ),
    )
    for index in range(0, len(modes), 2):
        columns = st.columns(2)
        for column, (kicker, title, detail, label, prompt) in zip(columns, modes[index:index + 2]):
            with column:
                with st.container(border=True):
                    st.markdown(f'<div class="aura-tool-kicker">{kicker}</div>', unsafe_allow_html=True)
                    st.markdown(f"#### {title}")
                    st.write(detail)
                    st.button(
                        label,
                        key=f"business_os_{kicker.casefold()}",
                        use_container_width=True,
                        on_click=_open_page,
                        args=("Home", prompt),
                    )

    st.subheader("Live operating status")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Reporting periods", len(operations["metrics"]))
    c2.metric("Department updates", len(operations["department_updates"]))
    c3.metric("Internal alerts", operations["counts"]["alerts"])
    c4.metric("Owner approvals", len(requests) + len(operations["pending_approvals"]))
    c5, c6, c7 = st.columns(3)
    c5.metric("AURA capabilities", capabilities["total"])
    c6.metric("Local capabilities", capabilities["by_status"].get("local_ready", 0))
    c7.metric("Open command tasks", len(command["open_tasks"]))
    st.caption(
        "External messages and every automation change remain approval-gated. "
        "No missing business number is replaced with sample data."
    )


def _status_label(status):
    return {
        "local_ready": "Available locally",
        "foundation_ready": "Guided foundation",
        "connection_required": "Connection required — inactive",
    }.get(status, str(status).replace("_", " ").title())


def _render_capabilities(profile, profile_store):
    del profile, profile_store
    summary = capability_summary()
    render_page_intro(
        "Capability library",
        "AURA capabilities",
        "One searchable library across Build, Run, Manage, and Grow. External "
        "features stay visible for planning but inactive until a secure connection is built.",
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total", summary["total"])
    c2.metric("Available locally", summary["by_status"].get("local_ready", 0))
    c3.metric("Guided foundations", summary["by_status"].get("foundation_ready", 0))
    c4.metric("Need connections", summary["by_status"].get("connection_required", 0))

    mode = st.radio("Operating mode", ["All", "Build", "Run", "Manage", "Grow"], horizontal=True)
    status = st.selectbox(
        "Readiness",
        ["All", "Available locally", "Guided foundation", "Connection required — inactive"],
    )
    status_lookup = {
        "Available locally": "local_ready",
        "Guided foundation": "foundation_ready",
        "Connection required — inactive": "connection_required",
    }
    search = st.text_input("Search capabilities", placeholder="Example: inventory, email, pricing, security")
    records = capability_catalog(
        mode=None if mode == "All" else mode,
        status=status_lookup.get(status),
        search=search or None,
    )
    st.caption(f"Showing {len(records)} capabilities")
    page_size = 20
    pages = max(1, (len(records) + page_size - 1) // page_size)
    page = st.number_input("Page", min_value=1, max_value=pages, value=1, step=1)
    visible = records[(int(page) - 1) * page_size:int(page) * page_size]
    for capability in visible:
        with st.container(border=True):
            header, action = st.columns([3, 1])
            with header:
                st.markdown(f"#### {capability['title']}")
                st.caption(
                    f"{capability['mode']} · {capability['category']} · "
                    f"{_status_label(capability['status'])}"
                )
                st.write(capability["intended_use"])
            with action:
                label = "Prepare with AURA" if capability["status"] == "connection_required" else "Use with AURA"
                prompt = (
                    f"[AURA CAPABILITY: {capability['id']}] The user selected "
                    f"{capability['title']}. Intended use: {capability['intended_use']} "
                    f"Readiness: {capability['status']}. "
                    "Use existing verified data and local tools where available. If a connection "
                    "or production service is required, state that it is inactive, explain the "
                    "exact setup prerequisites, and do not claim to execute it. Ask only for the "
                    "minimum information needed for the next safe step."
                )
                st.button(
                    label, key=f"capability_{capability['id']}", use_container_width=True,
                    on_click=_open_page, args=("Home", prompt),
                )


def _connection_checklist_markdown(checklist):
    lines = [
        "# AURA external connection checklist",
        "",
        "All providers in this release are inactive. Registration in this list is not activation.",
        "",
        "Before any activation: encrypted secret storage, least-privilege OAuth scopes, webhook "
        "signature verification, tenant isolation, audit logging, owner authorization, retries, "
        "and a provider sandbox test must pass.",
        "",
    ]
    for item in checklist["connections"]:
        lines.extend([
            f"## {item['name']}",
            "",
            f"Intended use: {item['intended_use']}",
            "",
            "Requirements:",
            *[f"- {value}" for value in item["requirements"]],
            "",
            "Permissions/scopes:",
            *[f"- {value}" for value in item["permissions"]],
            "",
        ])
    return "\n".join(lines)


def _render_connections(profile, profile_store):
    del profile, profile_store
    checklist = IntegrationRegistry().checklist()
    render_page_intro(
        "External systems",
        "Connections",
        "See what AURA can connect to later, what each connection requires, and why every provider is locked today.",
    )
    st.warning(
        "External connections are intentionally inactive. AURA can prepare setup and explain "
        "requirements, but it cannot read, send, publish, charge, or modify anything outside AURA."
    )
    st.caption(
        "A connection will only become eligible for activation after secure credential storage, "
        "scope verification, webhook validation, tenant isolation, and owner authorization exist."
    )
    st.download_button(
        "Download connection checklist",
        data=_connection_checklist_markdown(checklist),
        file_name="AURA-external-connection-checklist.md",
        mime="text/markdown",
        use_container_width=True,
    )
    search = st.text_input("Search connections", placeholder="Example: Gmail, payments, accounting")
    records = checklist["connections"]
    if search:
        needle = search.casefold()
        records = [item for item in records if needle in json.dumps(item).casefold()]
    for item in records:
        with st.expander(f"○ {item['name']} — Not connected"):
            st.write(item["intended_use"])
            st.markdown("**Required later**")
            for requirement in item["requirements"]:
                st.write(f"- {requirement}")
            st.markdown("**Minimum permissions/scopes**")
            for permission in item["permissions"]:
                st.write(f"- {permission}")
            prompt = (
                f"[AURA CONNECTION GUIDE: {item['provider']}] Explain how {item['name']} would "
                f"support this business and guide me through preparing the prerequisites. The "
                "connection is inactive, so do not request secrets in chat and do not claim it is connected."
            )
            st.button(
                "Prepare connection with AURA",
                key=f"connection_{item['provider']}",
                use_container_width=True,
                on_click=_open_page,
                args=("Home", prompt),
            )


def _render_startup_hub(profile, profile_store):
    context = dict(getattr(profile, "onboarding_context", {}) or {})
    workspace = _workspace(profile)
    roadmap = build_startup_roadmap(context)
    completed_ids = workspace.get("roadmap_completed", [])
    if not isinstance(completed_ids, list):
        completed_ids = []
    completed, total, percent = roadmap_progress(completed_ids, roadmap)

    render_page_intro(
        "Build from evidence",
        "Startup Hub",
        "Turn an idea into a validated offer, workable numbers, and a repeatable customer plan without losing the evidence behind it.",
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Roadmap progress", f"{percent}%")
    col2.metric("Milestones", f"{completed}/{total}")
    col3.metric("Current stage", str(context.get("stage") or "Just exploring"))
    st.progress(percent / 100)

    recommended_slug = recommended_tool_slug(context.get("stage"))
    recommended = next(
        tool for tool in get_startup_tools() if tool.slug == recommended_slug
    )
    st.info(
        f"Recommended next: **{recommended.title}** — {recommended.description}"
    )

    st.subheader("Your tools")
    for index in range(0, len(get_startup_tools()), 2):
        columns = st.columns(2)
        for column, tool in zip(columns, get_startup_tools()[index : index + 2]):
            with column:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="aura-tool-kicker">{tool.phase}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {tool.title}")
                    st.write(tool.description)
                    st.caption(tool.outcome)
                    st.button(
                        tool.action_label,
                        key=f"open_{tool.slug}",
                        use_container_width=True,
                        on_click=_open_page,
                        args=("Home", tool.guided_prompt),
                    )

    st.subheader("Start → run → grow roadmap")
    selected_ids = []
    for task in roadmap:
        checked = st.checkbox(
            f"{task.phase} · {task.title}",
            value=task.task_id in completed_ids,
            key=f"startup_roadmap_{profile.user_id}_{task.task_id}",
        )
        if checked:
            selected_ids.append(task.task_id)
        st.caption(task.detail)

    if st.button("Save roadmap progress", use_container_width=True):
        _save_workspace_section(
            profile,
            profile_store,
            "roadmap_completed",
            selected_ids,
        )
        st.success("Roadmap progress saved.")


def _dashboard_recommendation(operations, roadmap_percent, active_automations):
    pending = len(operations["pending_approvals"])
    if pending:
        text = f"Review the {pending} queued message{'s' if pending != 1 else ''} waiting for approval before starting more outreach."
        return text, "Review queued messages", f"[AURA GUIDED ACTION: APPROVALS] {text} Show me each queued action and guide me through reviewing it. Do not approve or send anything until I explicitly confirm it."
    if operations["lead_pipeline"]["hot"]:
        text = "Follow up with your hot leads first; they have the strongest urgency and budget fit."
        return text, "Follow up hot leads", f"[AURA GUIDED ACTION: LEAD FOLLOW-UP] {text} Show me the hot leads, draft the right follow-up, and ask before queueing or sending anything."
    if not operations["counts"]["leads"]:
        text = "Build a first lead list and create focused outreach for it."
        return text, "Build my lead list", "[AURA GUIDED ACTION: LEAD LIST] Help me define and build my first qualified lead list. Ask about my ideal customer and offer one question at a time, then help me prepare focused outreach."
    if roadmap_percent < 100:
        text = "Complete the next startup roadmap milestone and turn it into an action plan."
        return text, "Continue my roadmap", "[AURA GUIDED ACTION: ROADMAP] Review my saved startup progress, identify the next incomplete milestone, and guide me through completing it now. Do any work you can with your tools."
    if not active_automations:
        text = "Automate one repeated weekly review so important work does not depend on memory."
        return text, "Set up weekly review", "[AURA GUIDED ACTION: AUTOMATION] Help me create the most useful weekly business review. Recommend the action, then ask me to confirm its schedule before creating it."
    text = "Review this dashboard and identify the highest-impact action for this week."
    return text, "Plan my next action", "[AURA GUIDED ACTION: PRIORITY] Review my real dashboard data and help me complete the highest-impact action for this week."


def _render_dashboard(profile, profile_store):
    del profile_store
    business_id = f"{profile.user_id}_business_01"
    operations = OperationsHub().dashboard(business_id)
    command_center = BusinessCommandCenter()
    command = command_center.dashboard(business_id)
    briefing = command_center.executive_briefing(business_id, operations)
    automations = AutomationStore().list(business_id)
    workspace = _workspace(profile)
    context = dict(getattr(profile, "onboarding_context", {}) or {})
    roadmap = build_startup_roadmap(context)
    completed_ids = workspace.get("roadmap_completed", [])
    completed_ids = completed_ids if isinstance(completed_ids, list) else []
    _, _, roadmap_percent = roadmap_progress(completed_ids, roadmap)
    active_automations = sum(item.get("status") == "active" for item in automations)

    render_page_intro(
        "Live overview",
        "Dashboard",
        "A decision-ready view built only from information you provide and systems AURA can verify.",
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Leads", operations["counts"]["leads"])
    col2.metric("Customers", operations["counts"]["customers"])
    col3.metric("Pending approvals", len(operations["pending_approvals"]))
    col4.metric("Active automations", active_automations)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active goals", sum(item.get("status") == "active" for item in command["goals"]))
    c2.metric("Open tasks", len(command["open_tasks"]))
    c3.metric("Open risks", len(command["high_risks"]))
    c4.metric("Low stock", len(command["low_stock"]))

    with st.expander("Daily executive briefing", expanded=True):
        for priority in briefing["priorities"]:
            st.write(f"- {priority}")
        st.caption(briefing["data_basis"])

    recommendation, action_label, action_prompt = _dashboard_recommendation(
        operations, roadmap_percent, active_automations
    )
    with st.container(border=True):
        st.markdown("#### AURA recommendation")
        st.write(recommendation)
        st.button(
            action_label, use_container_width=True,
            on_click=_open_page, args=("Home", action_prompt),
        )

    st.subheader("Business performance")
    metrics = operations["metrics"]
    if metrics:
        current = metrics[-1]
        currency = current.get("currency", "")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Revenue", f"{currency} {current['revenue']:,.2f}")
        c2.metric("Expenses", f"{currency} {current['expenses']:,.2f}")
        c3.metric("Net profit", f"{currency} {current['net_profit']:,.2f}")
        c4.metric("Conversion", f"{current['conversion_rate']:.1f}%")
        if len(metrics) > 1:
            st.line_chart({
                "Revenue": [item["revenue"] for item in metrics],
                "Expenses": [item["expenses"] for item in metrics],
                "Net profit": [item["net_profit"] for item in metrics],
            })
    else:
        st.info("No verified performance period has been recorded yet.")
        st.button(
            "Update business performance", use_container_width=True,
            on_click=_open_page,
            args=("Home", "[AURA GUIDED ACTION: BUSINESS METRICS] Help me update the dashboard with my latest real reporting period. Ask one question at a time for period, currency, revenue, expenses, customers, leads, and conversions, then record the metrics yourself."),
        )

    left, right = st.columns(2)
    with left:
        st.subheader("Lead pipeline")
        pipeline = operations["lead_pipeline"]
        if sum(pipeline.values()):
            st.bar_chart({
                "Hot": [pipeline["hot"]],
                "Warm": [pipeline["warm"]],
                "Nurture": [pipeline["nurture"]],
            })
        else:
            st.info("No leads have been routed yet.")
        st.caption(f"Hot {pipeline['hot']} · Warm {pipeline['warm']} · Nurture {pipeline['nurture']}")
        st.subheader("Startup progress")
        st.progress(roadmap_percent / 100)
        st.caption(f"{roadmap_percent}% of the current roadmap completed")
    with right:
        st.subheader("Systems")
        integrations = {item["provider"]: item for item in operations["integrations"]}
        for provider_id in ("whatsapp_business", "gmail"):
            integration = integrations[provider_id]
            st.write(f"**{integration['name']}:** Inactive — connection required")
        st.write(f"**Registered external systems:** {len(integrations)}")
        st.write("**Active external systems:** 0")
        st.button(
            "View connection requirements", key="view_all_connections",
            use_container_width=True, on_click=_open_page, args=("Connections",),
        )
        st.write(f"**Active alerts:** {operations['counts']['alerts']}")
        st.write(f"**Draft assets:** {operations['counts']['assets']}")
        st.write(f"**Onboarding customers:** {operations['counts']['customers']}")

    left, right = st.columns(2)
    with left:
        st.subheader("Goals and tasks")
        if not command["goals"] and not command["open_tasks"]:
            st.caption("No goals or tasks recorded yet.")
        for goal in command["goals"][-3:]:
            st.write(f"**Goal:** {goal['title']} — {goal['progress_percent']:.1f}%")
        for task in command["open_tasks"][:5]:
            st.write(f"**{task['priority'].title()}:** {task['title']} · {task['owner']}")
    with right:
        st.subheader("Risks and exceptions")
        if not command["high_risks"] and not command["low_stock"] and not command["open_tickets"]:
            st.caption("No recorded command-centre exceptions.")
        for risk in command["high_risks"][:4]:
            st.write(f"**Risk {risk['score']}/25:** {risk['title']}")
        for item in command["low_stock"][:4]:
            st.write(f"**Reorder:** {item['item']} · {item['quantity']} {item['unit']}")
        if command["open_tickets"]:
            st.write(f"**Open support tickets:** {len(command['open_tickets'])}")

    st.subheader("Recent activity")
    if not operations["recent_activity"]:
        st.caption("No operational activity yet. AURA will show leads, reports, proposals, messages, alerts, and metrics here.")
    for item in operations["recent_activity"][:6]:
        label = item.get("title") or item.get("name") or item.get("customer_name") or item.get("period") or item.get("kind", "Activity")
        st.write(f"**{str(item.get('kind', 'activity')).replace('_', ' ').title()}** · {label}")
        st.caption(item.get("created_at", ""))


def _render_automations(profile, profile_store):
    del profile_store
    store = AutomationStore()
    request_store = AutomationChangeRequestStore()
    manager = AutomationApprovalManager(store, request_store)
    business_id = f"{profile.user_id}_business_01"
    records = store.list(business_id)
    pending_requests = request_store.list(business_id, status="pending")
    operations_hub = OperationsHub()
    operations = operations_hub.dashboard(business_id)

    render_page_intro(
        "Owner approval centre",
        "Automations",
        "AURA can inspect automations and propose exact changes, but only the authenticated owner can approve a create, update, pause, resume, or deletion.",
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Automation approvals", len(pending_requests))
    col2.metric("WhatsApp", "Inactive")
    col3.metric("Gmail", "Inactive")
    st.caption("Configuration values never activate a provider by themselves. External execution remains locked.")

    if pending_requests:
        st.subheader("Owner approval required")
    for request in pending_requests:
        with st.container(border=True):
            change = str(request.get("change_type", "change")).title()
            payload = request.get("payload") or {}
            target = request.get("automation_id") or payload.get("name") or "New automation"
            st.markdown(f"#### {change} · {target}")
            if request.get("reason"):
                st.write(request["reason"])
            if payload:
                st.json(payload)
            approve_col, reject_col = st.columns(2)
            if approve_col.button(
                "Approve change",
                type="primary",
                key=f"approve_automation_{request['id']}",
                use_container_width=True,
            ):
                result = manager.approve(business_id, request["id"], profile.user_id)
                if result.get("approved"):
                    st.success("Owner-approved automation change applied.")
                    st.rerun()
                else:
                    st.error(result.get("reason", "The change could not be applied."))
            if reject_col.button(
                "Reject",
                key=f"reject_automation_{request['id']}",
                use_container_width=True,
            ):
                manager.reject(business_id, request["id"], profile.user_id)
                st.success("Automation change rejected.")
                st.rerun()

    pending_actions = operations["pending_approvals"]
    if pending_actions:
        st.subheader("External actions awaiting owner decision")
        st.caption(
            "Approval records the owner's decision, but delivery remains unavailable while "
            "external connections are inactive."
        )
    for action in pending_actions:
        with st.container(border=True):
            st.markdown(f"#### {str(action.get('channel', 'external')).title()} · {action.get('recipient', '')}")
            if action.get("subject"):
                st.write(f"**Subject:** {action['subject']}")
            st.write(action.get("message", ""))
            approve_col, reject_col = st.columns(2)
            if approve_col.button(
                "Approve action", key=f"approve_external_{action['id']}", use_container_width=True
            ):
                operations_hub.approve_action(business_id, action["id"], profile.user_id)
                st.success("Owner approval recorded. Delivery remains locked until the provider is connected.")
                st.rerun()
            if reject_col.button(
                "Reject action", key=f"reject_external_{action['id']}", use_container_width=True
            ):
                operations_hub.reject_action(business_id, action["id"], profile.user_id)
                st.success("External action rejected.")
                st.rerun()

    if not records:
        st.info(
            "No approved automations yet. You can ask AURA to recommend or propose "
            "one, then review the exact request on this page."
        )
    else:
        active = sum(item.get("status") == "active" for item in records)
        col1, col2 = st.columns(2)
        col1.metric("Approved automations", len(records))
        col2.metric("Active", active)
        for item in records:
            with st.container(border=True):
                st.markdown(f"#### {item.get('name', 'Automation')}")
                st.caption(
                    f"{str(item.get('frequency', 'manual')).title()} · "
                    f"{str(item.get('status', 'unknown')).title()}"
                )
                st.write(item.get("instructions", ""))
                next_run = item.get("next_run_at")
                if next_run:
                    st.caption(f"Next scheduled run: {next_run}")
                if item.get("last_run_at"):
                    st.caption(f"Last run: {item['last_run_at']}")

    resolved = [item for item in request_store.list(business_id) if item.get("status") != "pending"]
    if resolved:
        with st.expander("Approval history"):
            for item in resolved[:20]:
                st.write(
                    f"**{str(item.get('change_type', '')).title()}** · "
                    f"{str(item.get('status', '')).title()}"
                )
                st.caption(item.get("resolved_at") or item.get("created_at", ""))


def _render_idea_validator(profile, profile_store):
    context = dict(getattr(profile, "onboarding_context", {}) or {})
    saved = _workspace(profile).get("idea_validation", {})
    saved = saved if isinstance(saved, Mapping) else {}

    st.title("Idea Validator")
    st.caption(
        "Rate the evidence you have today. This is a readiness check based on "
        "your answers—not a prediction that the business will succeed."
    )

    with st.form(f"idea_validator_{profile.user_id}"):
        business_idea = st.text_area(
            "Business idea",
            value=str(saved.get("business_idea") or context.get("business_idea") or ""),
            placeholder="Example: Bookkeeping and stock tracking for small shops.",
        )
        target_customer = st.text_input(
            "Target customer",
            value=str(saved.get("target_customer") or ""),
            placeholder="Example: independent grocery shop owners",
        )
        st.markdown("#### Evidence ratings")
        st.caption("1 = assumption only · 5 = repeated real-world evidence")
        problem_clarity = st.slider(
            "The problem is specific and repeatedly observed",
            1,
            5,
            int(saved.get("problem_clarity", 1)),
        )
        customer_clarity = st.slider(
            "The target customer is narrow and identifiable",
            1,
            5,
            int(saved.get("customer_clarity", 1)),
        )
        urgency = st.slider(
            "Customers treat the problem as urgent or costly",
            1,
            5,
            int(saved.get("urgency", 1)),
        )
        willingness_to_pay = st.slider(
            "Customers already spend money or effort solving it",
            1,
            5,
            int(saved.get("willingness_to_pay", 1)),
        )
        customer_access = st.slider(
            "You can reliably reach and speak to these customers",
            1,
            5,
            int(saved.get("customer_access", 1)),
        )
        submitted = st.form_submit_button(
            "Validate idea",
            use_container_width=True,
        )

    output = dict(saved)
    if submitted:
        try:
            questions = build_customer_interview_questions(
                business_idea,
                target_customer,
            )
            result = calculate_validation_score(
                problem_clarity=problem_clarity,
                customer_clarity=customer_clarity,
                urgency=urgency,
                willingness_to_pay=willingness_to_pay,
                customer_access=customer_access,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            output = {
                "business_idea": business_idea.strip(),
                "target_customer": target_customer.strip(),
                "problem_clarity": problem_clarity,
                "customer_clarity": customer_clarity,
                "urgency": urgency,
                "willingness_to_pay": willingness_to_pay,
                "customer_access": customer_access,
                "result": result.to_dict(),
                "interview_questions": list(questions),
            }
            _save_workspace_section(
                profile,
                profile_store,
                "idea_validation",
                output,
            )
            st.success("Validation work saved.")

    result_data = output.get("result")
    if isinstance(result_data, Mapping):
        _render_validation_result(result_data, output.get("interview_questions", []))


def _render_validation_result(result: Mapping, questions):
    st.subheader("Validation result")
    col1, col2 = st.columns(2)
    col1.metric("Readiness score", f"{result.get('score', 0)}/100")
    col2.metric("Evidence band", str(result.get("band", "")))
    st.write(result.get("summary", ""))
    st.info(f"Next action: {result.get('next_action', '')}")
    st.markdown("#### Customer interview guide")
    for index, question in enumerate(questions, start=1):
        st.write(f"{index}. {question}")


def _render_offer_builder(profile, profile_store):
    saved = _workspace(profile).get("offer", {})
    saved = saved if isinstance(saved, Mapping) else {}

    st.title("Offer Builder")
    st.caption(
        "Make the offer clear enough that a potential customer immediately "
        "understands who it is for and what changes for them."
    )

    with st.form(f"offer_builder_{profile.user_id}"):
        target_customer = st.text_input(
            "Who is the offer for?",
            value=str(saved.get("target_customer") or ""),
            placeholder="Example: small retailers in Harare",
        )
        problem = st.text_area(
            "What painful problem do they have?",
            value=str(saved.get("problem") or ""),
            placeholder="Example: stock records are inaccurate and time-consuming.",
        )
        solution = st.text_area(
            "What will you provide?",
            value=str(saved.get("solution") or ""),
            placeholder="Example: a weekly mobile stock-record service",
        )
        outcome = st.text_input(
            "What result will the customer get?",
            value=str(saved.get("outcome") or ""),
            placeholder="Example: reduce stock-outs and know what to reorder",
        )
        submitted = st.form_submit_button(
            "Build offer",
            use_container_width=True,
        )

    output = dict(saved)
    if submitted:
        try:
            statement = build_offer_statement(
                target_customer=target_customer,
                problem=problem,
                solution=solution,
                outcome=outcome,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            output = {
                "target_customer": target_customer.strip(),
                "problem": problem.strip(),
                "solution": solution.strip(),
                "outcome": outcome.strip(),
                "statement": statement,
            }
            _save_workspace_section(profile, profile_store, "offer", output)
            st.success("Offer saved.")

    if output.get("statement"):
        st.subheader("Your offer")
        st.markdown(
            (
                '<div class="aura-saved-output">'
                f'{html.escape(str(output["statement"]))}'
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        st.caption(
            "Use this as a working version. Change it when customer evidence "
            "shows that the problem, outcome, or audience is wrong."
        )


def _render_pricing_calculator(profile, profile_store):
    saved = _workspace(profile).get("pricing", {})
    saved = saved if isinstance(saved, Mapping) else {}
    saved_result = saved.get("result", {})
    saved_result = saved_result if isinstance(saved_result, Mapping) else {}

    st.title("Pricing Calculator")
    st.caption(
        "Check the basic economics using your own figures. Tax, financing, and "
        "owner salary are not added unless you include them in the costs."
    )

    currency_options = ["USD", "ZiG", "ZAR"]
    saved_currency = str(saved.get("currency") or "USD")
    if saved_currency not in currency_options:
        saved_currency = "USD"

    with st.form(f"pricing_calculator_{profile.user_id}"):
        currency = st.selectbox(
            "Currency",
            currency_options,
            index=currency_options.index(saved_currency),
        )
        selling_price = st.number_input(
            "Selling price per sale",
            min_value=0.0,
            value=float(saved_result.get("selling_price", 0.0)),
            step=1.0,
        )
        variable_cost = st.number_input(
            "Direct cost per sale",
            min_value=0.0,
            value=float(saved_result.get("variable_cost", 0.0)),
            step=1.0,
            help="Costs that increase when you make one more sale.",
        )
        monthly_fixed_cost = st.number_input(
            "Monthly fixed costs",
            min_value=0.0,
            value=float(saved_result.get("monthly_fixed_cost", 0.0)),
            step=1.0,
        )
        expected_monthly_sales = st.number_input(
            "Expected sales per month",
            min_value=0,
            value=int(saved_result.get("expected_monthly_sales", 0)),
            step=1,
        )
        submitted = st.form_submit_button(
            "Calculate pricing",
            use_container_width=True,
        )

    output = dict(saved)
    if submitted:
        try:
            result = calculate_unit_economics(
                selling_price=selling_price,
                variable_cost=variable_cost,
                monthly_fixed_cost=monthly_fixed_cost,
                expected_monthly_sales=int(expected_monthly_sales),
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            output = {"currency": currency, "result": result.to_dict()}
            _save_workspace_section(profile, profile_store, "pricing", output)
            st.success("Pricing calculation saved.")

    result_data = output.get("result")
    if isinstance(result_data, Mapping) and result_data:
        _render_pricing_result(str(output.get("currency") or "USD"), result_data)


def _render_pricing_result(currency: str, result: Mapping):
    st.subheader("Unit economics")
    columns = st.columns(4)
    columns[0].metric(
        "Contribution / sale",
        _money(currency, result.get("contribution_per_sale", 0)),
    )
    columns[1].metric(
        "Gross margin",
        f"{float(result.get('gross_margin_percent', 0)):.1f}%",
    )
    break_even = result.get("break_even_units")
    columns[2].metric(
        "Break-even sales",
        str(break_even) if break_even is not None else "Not reachable",
    )
    columns[3].metric(
        "Expected monthly result",
        _money(currency, result.get("expected_monthly_profit", 0)),
    )
    if float(result.get("contribution_per_sale", 0)) <= 0:
        st.error(
            "Each sale currently loses money before fixed costs. Increase the "
            "price or reduce the direct cost before relying on volume."
        )
    else:
        st.caption(
            "Expected result = (contribution per sale × expected sales) − "
            "monthly fixed costs."
        )


def _render_launch_planner(profile, profile_store):
    saved = _workspace(profile).get("launch_plan", {})
    saved = saved if isinstance(saved, Mapping) else {}

    st.title("Launch Planner")
    st.caption(
        "Set an activity target you control, then learn from replies, calls, "
        "objections, sales, and delivery effort."
    )

    channel_options = [
        "WhatsApp",
        "Direct messages",
        "Phone calls",
        "Email",
        "In person",
        "Partnerships",
    ]
    saved_channel = str(saved.get("channel") or "WhatsApp")
    if saved_channel not in channel_options:
        saved_channel = "WhatsApp"

    with st.form(f"launch_planner_{profile.user_id}"):
        goal = st.text_input(
            "Launch goal",
            value=str(saved.get("goal") or ""),
            placeholder="Example: win the first three paying customers",
        )
        audience = st.text_input(
            "Who will you contact?",
            value=str(saved.get("audience") or ""),
            placeholder="Example: independent restaurant owners in Harare",
        )
        channel = st.selectbox(
            "Primary channel",
            channel_options,
            index=channel_options.index(saved_channel),
        )
        weekly_outreach = st.number_input(
            "New prospects to contact each week",
            min_value=1,
            max_value=10000,
            value=int(saved.get("weekly_outreach", 10)),
            step=1,
        )
        weeks = st.slider(
            "Plan length in weeks",
            1,
            12,
            int(saved.get("weeks", 4)),
        )
        submitted = st.form_submit_button(
            "Build launch plan",
            use_container_width=True,
        )

    output = dict(saved)
    if submitted:
        try:
            plan = build_launch_plan(
                goal=goal,
                audience=audience,
                channel=channel,
                weekly_outreach=int(weekly_outreach),
                weeks=weeks,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            output = plan.to_dict()
            _save_workspace_section(profile, profile_store, "launch_plan", output)
            st.success("Launch plan saved.")

    if output.get("schedule"):
        st.subheader("Your launch schedule")
        col1, col2 = st.columns(2)
        col1.metric("Weeks", str(output.get("weeks")))
        col2.metric(
            "Planned new outreach",
            str(output.get("total_planned_outreach")),
        )
        for item in output.get("schedule", []):
            if not isinstance(item, Mapping):
                continue
            with st.expander(
                f"Week {item.get('week')} · {item.get('focus')}",
                expanded=item.get("week") == 1,
            ):
                for action in item.get("actions", []):
                    st.write(f"• {action}")


def _money(currency: str, amount: object) -> str:
    try:
        number = float(amount)
    except (TypeError, ValueError):
        number = 0.0
    return f"{currency} {number:,.2f}"
