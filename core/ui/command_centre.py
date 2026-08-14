"""Owner-facing command centre for AURA's local operating records."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import streamlit as st

from core.business.command_center import BusinessCommandCenter
from core.operations import OperationsHub
from core.ui.product_design import render_empty_state, render_page_intro


def _business_id(profile) -> str:
    return f"{profile.user_id}_business_01"


def _flash(message: str) -> None:
    st.session_state.aura_command_flash = message
    st.rerun()


def _show_flash() -> None:
    message = st.session_state.pop("aura_command_flash", None)
    if message:
        st.success(message)


def _date_label(value) -> str:
    if not value:
        return "No due date"
    raw = str(value)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return raw
    return parsed.strftime("%d %b %Y")


def _render_today(center, business_id, data, command, operations) -> None:
    briefing = center.executive_briefing(business_id, operations)
    st.markdown("### Today’s owner briefing")
    st.caption("A deterministic priority list from recorded exceptions—not invented urgency.")
    for index, priority in enumerate(briefing["priorities"], start=1):
        st.markdown(
            (
                '<div class="aura-card" style="margin-bottom:.55rem">'
                f'<div class="aura-card-label">Priority {index:02d}</div>'
                f'<div class="aura-card-title">{priority}</div>'
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    st.markdown("### Work queue")
    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("#### Open tasks")
        if not command["open_tasks"]:
            render_empty_state("No open tasks", "Create one below or ask AURA to turn a goal into next actions.")
        for task in command["open_tasks"][:8]:
            with st.container(border=True):
                detail, action = st.columns([4, 1])
                with detail:
                    st.markdown(f"**{task['title']}**")
                    st.caption(
                        f"{str(task.get('priority', 'medium')).title()} priority · "
                        f"{task.get('owner', 'Owner')} · {_date_label(task.get('due_date'))}"
                    )
                if action.button("Complete", key=f"today_complete_{task['id']}", use_container_width=True):
                    center.complete_task(business_id, task["id"], actor=profile_actor(task))
                    _flash("Task completed and added to the audit trail.")
    with right:
        st.markdown("#### Exceptions")
        exception_count = 0
        for risk in command["high_risks"][:4]:
            exception_count += 1
            st.error(f"Risk {risk['score']}/25 · {risk['title']}")
        for item in command["low_stock"][:4]:
            exception_count += 1
            st.warning(f"Reorder · {item['item']} ({item['quantity']} {item['unit']})")
        for ticket in command["open_tickets"][:4]:
            exception_count += 1
            st.info(f"Support · {ticket['customer']}: {ticket['issue']}")
        if not exception_count:
            render_empty_state("No active exceptions", "High risks, low stock, and open support issues will appear here.")


def profile_actor(record) -> str:
    return str(record.get("owner") or "owner")


def _render_goals_and_tasks(center, business_id, data) -> None:
    goals_tab, tasks_tab = st.tabs(["Goals", "Tasks"])
    with goals_tab:
        with st.expander("Add a goal"):
            with st.form("command_add_goal", clear_on_submit=True):
                title = st.text_input("Goal", placeholder="Reach monthly recurring revenue")
                metric = st.text_input("Metric", placeholder="Monthly revenue")
                c1, c2 = st.columns(2)
                target = c1.number_input("Target", min_value=0.0, step=1.0)
                current = c2.number_input("Current", min_value=0.0, step=1.0)
                due_date = st.text_input("Due date (optional)", placeholder="2026-12-31")
                submitted = st.form_submit_button("Add goal", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.create_goal(business_id, title, metric, target, current, due_date or None)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Goal added to the command centre.")

        if not data["goals"]:
            render_empty_state("No goals yet", "Add one measurable outcome so AURA can connect daily work to it.")
        for goal in reversed(data["goals"]):
            with st.container(border=True):
                heading, status = st.columns([4, 1])
                heading.markdown(f"#### {goal['title']}")
                status.caption(str(goal.get("status", "active")).title())
                st.caption(
                    f"{goal['metric']} · {goal['current']:,.2f} of {goal['target']:,.2f} · "
                    f"{_date_label(goal.get('due_date'))}"
                )
                st.progress(min(1.0, max(0.0, float(goal.get("progress_percent", 0))) / 100))
                with st.form(f"update_goal_{goal['id']}"):
                    value, action = st.columns([3, 1])
                    updated_current = value.number_input(
                        "Record current value", value=float(goal.get("current", 0)), step=1.0,
                        key=f"goal_value_{goal['id']}",
                    )
                    update = action.form_submit_button("Update", use_container_width=True)
                if update:
                    center.update_goal_progress(business_id, goal["id"], updated_current)
                    _flash("Goal progress updated.")

    with tasks_tab:
        with st.expander("Add a task"):
            with st.form("command_add_task", clear_on_submit=True):
                title = st.text_input("Task", placeholder="Call the three qualified leads")
                c1, c2 = st.columns(2)
                owner = c1.text_input("Owner", value="Owner")
                priority = c2.selectbox("Priority", ["low", "medium", "high", "critical"], index=1)
                due_date = st.text_input("Due date (optional)", placeholder="2026-08-21")
                submitted = st.form_submit_button("Add task", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.create_task(business_id, title, owner, priority, due_date or None, source="command_centre")
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Task added to the work queue.")

        open_tasks = [item for item in data["tasks"] if item.get("status") == "open"]
        completed_tasks = [item for item in data["tasks"] if item.get("status") == "completed"]
        if not open_tasks:
            render_empty_state("Nothing in the work queue", "Add the next concrete action instead of keeping it in your head.")
        for task in reversed(open_tasks):
            with st.container(border=True):
                detail, action = st.columns([4, 1])
                detail.markdown(f"**{task['title']}**")
                detail.caption(
                    f"{task['priority'].title()} · {task['owner']} · {_date_label(task.get('due_date'))}"
                )
                if action.button("Complete", key=f"complete_task_{task['id']}", use_container_width=True):
                    center.complete_task(business_id, task["id"])
                    _flash("Task completed.")
        if completed_tasks:
            with st.expander(f"Completed ({len(completed_tasks)})"):
                for task in reversed(completed_tasks[-20:]):
                    detail, action = st.columns([4, 1])
                    detail.write(f"✓ {task['title']}")
                    if action.button("Reopen", key=f"reopen_task_{task['id']}"):
                        center.reopen_task(business_id, task["id"])
                        _flash("Task reopened.")


def _render_operations(center, business_id, data) -> None:
    inventory_tab, supplier_tab, support_tab = st.tabs(["Inventory", "Suppliers", "Support"])
    with inventory_tab:
        with st.expander("Record inventory item"):
            with st.form("command_add_inventory", clear_on_submit=True):
                item = st.text_input("Item", placeholder="Car shampoo")
                c1, c2, c3 = st.columns(3)
                quantity = c1.number_input("Quantity", min_value=0.0, step=1.0)
                reorder = c2.number_input("Reorder level", min_value=0.0, step=1.0)
                unit = c3.text_input("Unit", value="units")
                submitted = st.form_submit_button("Save inventory item", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.record_inventory(business_id, item, quantity, reorder, unit)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Inventory item recorded.")

        if not data["inventory"]:
            render_empty_state("No inventory recorded", "Only track stock that matters to delivery or cash flow.")
        for item in reversed(data["inventory"]):
            with st.container(border=True):
                st.markdown(f"**{item['item']}**")
                st.caption(
                    f"{item['quantity']:,.2f} {item['unit']} · Reorder at {item['reorder_level']:,.2f} · "
                    f"{item['stock_status'].title()}"
                )
                with st.form(f"adjust_stock_{item['id']}"):
                    value, level, action = st.columns([2, 2, 1])
                    quantity = value.number_input("New quantity", min_value=0.0, value=float(item["quantity"]), key=f"qty_{item['id']}")
                    reorder = level.number_input("Reorder level", min_value=0.0, value=float(item["reorder_level"]), key=f"reorder_{item['id']}")
                    update = action.form_submit_button("Update", use_container_width=True)
                if update:
                    center.adjust_inventory(business_id, item["id"], quantity, reorder)
                    _flash("Stock level updated.")

    with supplier_tab:
        with st.expander("Add supplier"):
            with st.form("command_add_supplier", clear_on_submit=True):
                c1, c2 = st.columns(2)
                name = c1.text_input("Supplier")
                item = c2.text_input("Supplies")
                contact = st.text_input("Contact")
                lead_time = st.number_input("Lead time (days)", min_value=0, step=1)
                risk_notes = st.text_area("Risk notes (optional)")
                submitted = st.form_submit_button("Add supplier", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.add_supplier(business_id, name, item, contact, lead_time, risk_notes)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Supplier recorded.")
        if not data["suppliers"]:
            render_empty_state("No suppliers recorded", "Keep the contact and lead-time facts AURA needs for operational planning.")
        for supplier in reversed(data["suppliers"]):
            with st.container(border=True):
                st.markdown(f"**{supplier['name']}** · {supplier['item']}")
                st.caption(f"{supplier['contact']} · {supplier['lead_time_days']} day lead time")
                if supplier.get("risk_notes"):
                    st.write(supplier["risk_notes"])

    with support_tab:
        with st.expander("Open support ticket"):
            with st.form("command_add_ticket", clear_on_submit=True):
                customer = st.text_input("Customer")
                issue = st.text_area("Issue")
                c1, c2 = st.columns(2)
                priority = c1.selectbox("Priority", ["low", "medium", "high", "critical"], index=1)
                owner = c2.text_input("Owner", value="Owner")
                submitted = st.form_submit_button("Open ticket", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.create_support_ticket(business_id, customer, issue, priority, owner)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Support ticket opened.")
        open_tickets = [item for item in data["support_tickets"] if item.get("status") == "open"]
        if not open_tickets:
            render_empty_state("No open support issues", "Customer problems will stay visible until they are resolved.")
        for ticket in reversed(open_tickets):
            with st.container(border=True):
                st.markdown(f"**{ticket['customer']}** · {ticket['issue']}")
                st.caption(f"{ticket['priority'].title()} · {ticket['owner']}")
                with st.form(f"close_ticket_{ticket['id']}"):
                    resolution = st.text_input("Resolution", key=f"resolution_{ticket['id']}")
                    close = st.form_submit_button("Close ticket")
                if close:
                    try:
                        center.close_support_ticket(business_id, ticket["id"], resolution)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        _flash("Support ticket closed.")


def _render_knowledge(center, business_id, data) -> None:
    knowledge_tab, decisions_tab, risks_tab = st.tabs(["Knowledge", "Decisions", "Risks"])
    with knowledge_tab:
        with st.expander("Add verified business knowledge"):
            with st.form("command_add_knowledge", clear_on_submit=True):
                title = st.text_input("Title")
                content = st.text_area("Knowledge")
                source = st.selectbox("Source", ["owner", "customer_interview", "business_record", "aura_inference"])
                source_uri = st.text_input("Source link or reference (optional)")
                submitted = st.form_submit_button("Save knowledge", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.add_knowledge(business_id, title, content, source, source_uri or None)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Business knowledge saved.")
        query = st.text_input("Search knowledge", placeholder="customer preferences, Friday demand, pricing…")
        records = center.search_knowledge(business_id, query)["results"] if query.strip() else list(reversed(data["knowledge"][-20:]))
        if not records:
            render_empty_state("No matching knowledge", "Record facts, evidence, and lessons you want AURA to reuse.")
        for item in records:
            with st.container(border=True):
                st.markdown(f"**{item['title']}**")
                st.write(item["content"])
                st.caption(f"Source: {item['source']} · {'Verified source' if item.get('verified_source') else 'Inference'}")

    with decisions_tab:
        with st.expander("Record a decision"):
            with st.form("command_add_decision", clear_on_submit=True):
                decision = st.text_area("Decision")
                evidence = st.text_area("Evidence used")
                alternatives = st.text_input("Alternatives considered", help="Separate alternatives with |")
                c1, c2 = st.columns(2)
                owner = c1.text_input("Owner", value="Owner")
                review_date = c2.text_input("Review date (optional)", placeholder="2026-11-01")
                submitted = st.form_submit_button("Record decision", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.record_decision(business_id, decision, evidence, alternatives, owner, review_date or None)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Decision recorded with its evidence.")
        if not data["decisions"]:
            render_empty_state("No decisions recorded", "Capture the why, not only the outcome, so it can be reviewed later.")
        for item in reversed(data["decisions"]):
            with st.container(border=True):
                st.markdown(f"**{item['decision']}**")
                st.write(item["evidence"])
                st.caption(f"Owner: {item['owner']} · Review: {_date_label(item.get('review_date'))}")

    with risks_tab:
        with st.expander("Add a risk"):
            with st.form("command_add_risk", clear_on_submit=True):
                title = st.text_input("Risk")
                c1, c2 = st.columns(2)
                likelihood = c1.slider("Likelihood", 1, 5, 3)
                impact = c2.slider("Impact", 1, 5, 3)
                mitigation = st.text_area("Mitigation")
                owner = st.text_input("Owner", value="Owner")
                submitted = st.form_submit_button("Add risk", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.create_risk(business_id, title, likelihood, impact, mitigation, owner)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Risk added to the register.")
        open_risks = [item for item in data["risks"] if item.get("status") == "open"]
        if not open_risks:
            render_empty_state("No open risks", "Record material risks before they become silent surprises.")
        for risk in sorted(open_risks, key=lambda item: item.get("score", 0), reverse=True):
            with st.container(border=True):
                st.markdown(f"**{risk['title']}** · Score {risk['score']}/25")
                st.write(f"Mitigation: {risk['mitigation']}")
                with st.form(f"resolve_risk_{risk['id']}"):
                    resolution = st.text_input("Resolution evidence", key=f"risk_resolution_{risk['id']}")
                    resolve = st.form_submit_button("Resolve risk")
                if resolve:
                    try:
                        center.resolve_risk(business_id, risk["id"], resolution)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        _flash("Risk resolved and preserved in history.")


def _render_finance_and_growth(center, business_id, data) -> None:
    finance_tab, growth_tab = st.tabs(["Expenses & runway", "Growth experiments"])
    with finance_tab:
        with st.expander("Record an expense"):
            with st.form("command_add_expense", clear_on_submit=True):
                description = st.text_input("Description")
                c1, c2 = st.columns(2)
                amount = c1.number_input("Amount", min_value=0.0, step=1.0)
                currency = c2.selectbox("Currency", ["USD", "ZiG", "ZAR"])
                c3, c4 = st.columns(2)
                category = c3.text_input("Category", placeholder="Marketing")
                period = c4.text_input("Period", placeholder="2026-08")
                submitted = st.form_submit_button("Record expense", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.record_expense(business_id, description, amount, currency, category, period)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Expense recorded.")
        totals = {}
        for expense in data["expenses"]:
            totals[expense["currency"]] = totals.get(expense["currency"], 0) + float(expense["amount"])
        if totals:
            columns = st.columns(len(totals))
            for column, (currency, total) in zip(columns, sorted(totals.items())):
                column.metric(f"Recorded expenses · {currency}", f"{total:,.2f}")
        else:
            render_empty_state("No expenses recorded", "Use verified figures so later profitability and runway work is explainable.")
        for expense in reversed(data["expenses"][-15:]):
            st.write(f"**{expense['currency']} {expense['amount']:,.2f}** · {expense['description']}")
            st.caption(f"{expense['category']} · {expense['period']}")

        st.markdown("#### Cash runway check")
        with st.form("command_runway_calculator"):
            c1, c2, c3 = st.columns(3)
            cash = c1.number_input("Cash balance", min_value=0.0, step=10.0)
            revenue = c2.number_input("Monthly revenue", min_value=0.0, step=10.0)
            expenses = c3.number_input("Monthly expenses", min_value=0.0, step=10.0)
            calculate = st.form_submit_button("Calculate runway", use_container_width=True)
        if calculate:
            result = center.cash_runway(cash, revenue, expenses)
            if result["cash_flow_positive"]:
                st.success("Current monthly cash flow is non-negative; a burn-based runway limit does not apply.")
            else:
                st.metric("Estimated runway", f"{result['runway_months']:.2f} months")

    with growth_tab:
        with st.expander("Create an experiment"):
            with st.form("command_add_experiment", clear_on_submit=True):
                name = st.text_input("Experiment")
                hypothesis = st.text_area("Hypothesis")
                metric = st.text_input("Success metric")
                c1, c2 = st.columns(2)
                budget = c1.number_input("Budget", min_value=0.0, step=1.0)
                duration = c2.number_input("Duration (days)", min_value=1, step=1)
                stop_condition = st.text_input("Stop condition")
                submitted = st.form_submit_button("Create experiment", type="primary", use_container_width=True)
            if submitted:
                try:
                    center.create_experiment(business_id, name, hypothesis, metric, budget, duration, stop_condition)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _flash("Growth experiment created as a draft.")
        if not data["experiments"]:
            render_empty_state("No experiments yet", "Turn one evidence-backed growth idea into a measurable test.")
        for experiment in reversed(data["experiments"]):
            with st.container(border=True):
                st.markdown(f"**{experiment['name']}** · {experiment['status'].title()}")
                st.write(experiment["hypothesis"])
                st.caption(
                    f"Metric: {experiment['metric']} · Budget {experiment['budget']:,.2f} · "
                    f"{experiment['duration_days']} days"
                )
                with st.form(f"experiment_status_{experiment['id']}"):
                    c1, c2 = st.columns([1, 2])
                    statuses = ["draft", "running", "completed", "stopped"]
                    current = experiment.get("status", "draft")
                    status = c1.selectbox("Status", statuses, index=statuses.index(current) if current in statuses else 0)
                    note = c2.text_input("Result note", value=str(experiment.get("result_note") or ""))
                    update = st.form_submit_button("Update experiment")
                if update:
                    center.update_experiment_status(business_id, experiment["id"], status, note)
                    _flash("Experiment status updated.")


def _render_activity(center, business_id, data) -> None:
    st.markdown("### Audit trail")
    st.caption("A visible history of local command-centre creates and owner updates.")
    if not data["audit_events"]:
        render_empty_state("No activity yet", "Recorded actions will appear here with actor, time, and outcome.")
    for event in reversed(data["audit_events"][-50:]):
        st.write(f"**{str(event.get('action', 'activity')).replace('_', ' ').title()}**")
        st.caption(
            f"{event.get('actor', 'owner_or_aura')} · {_date_label(event.get('created_at'))} · "
            f"{event.get('outcome', 'recorded')}"
        )
    snapshot = center.export_snapshot(business_id)
    st.download_button(
        "Download command-centre records",
        data=json.dumps(snapshot, indent=2, ensure_ascii=False),
        file_name="AURA-command-centre-export.json",
        mime="application/json",
        use_container_width=True,
    )


def render_command_centre(profile, profile_store) -> None:
    del profile_store
    business_id = _business_id(profile)
    center = BusinessCommandCenter()
    operations = OperationsHub().dashboard(business_id)
    command = center.dashboard(business_id)
    data = center.export_snapshot(business_id)["collections"]

    render_page_intro(
        "Owner workspace",
        "Command Centre",
        "Plan the work, record operating facts, manage exceptions, and preserve the decisions behind the business.",
    )
    _show_flash()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active goals", sum(item.get("status") == "active" for item in data["goals"]))
    c2.metric("Open tasks", len(command["open_tasks"]))
    c3.metric("High risks", sum(item.get("score", 0) >= 15 for item in command["high_risks"]))
    c4.metric("Owner approvals", len(operations["pending_approvals"]))

    today, work, operations_tab, knowledge, finance, activity = st.tabs(
        ["Today", "Goals & tasks", "Operations", "Knowledge", "Finance & growth", "Activity"]
    )
    with today:
        _render_today(center, business_id, data, command, operations)
    with work:
        _render_goals_and_tasks(center, business_id, data)
    with operations_tab:
        _render_operations(center, business_id, data)
    with knowledge:
        _render_knowledge(center, business_id, data)
    with finance:
        _render_finance_and_growth(center, business_id, data)
    with activity:
        _render_activity(center, business_id, data)

