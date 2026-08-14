"""Persistent local command-centre records and deterministic business maths."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path


class BusinessCommandCenter:
    COLLECTIONS = (
        "goals", "tasks", "knowledge", "risks", "decisions", "inventory",
        "suppliers", "support_tickets", "expenses", "experiments", "audit_events",
    )

    def __init__(self, storage_dir="aura_platform/command_center"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, business_id):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(business_id)).strip("_")
        if not safe:
            raise ValueError("A valid business_id is required.")
        return self.storage_dir / f"{safe}.json"

    def _load(self, business_id):
        path = self._path(business_id)
        if not path.exists():
            return {key: [] for key in self.COLLECTIONS}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError):
            raw = {}
        return {key: list(raw.get(key, [])) for key in self.COLLECTIONS}

    def _save(self, business_id, data):
        path = self._path(business_id)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _text(value, field, required=True):
        cleaned = " ".join(str(value or "").strip().split())
        if required and not cleaned:
            raise ValueError(f"{field} is required.")
        return cleaned

    @staticmethod
    def _number(value, field, minimum=None):
        result = float(value)
        if not isfinite(result) or (minimum is not None and result < minimum):
            raise ValueError(f"{field} must be a valid number.")
        return result

    @staticmethod
    def _record(kind, **fields):
        return {"id": str(uuid.uuid4()), "kind": kind,
                "created_at": datetime.now(timezone.utc).isoformat(), **fields}

    def _append(self, business_id, collection, record, actor="owner_or_aura"):
        data = self._load(business_id)
        data[collection].append(record)
        if collection != "audit_events":
            data["audit_events"].append(self._record(
                "audit_event", action=f"create_{record['kind']}",
                target_id=record["id"], actor=actor, outcome="recorded",
            ))
        self._save(business_id, data)
        return record

    def _update_record(self, business_id, collection, record_id, changes, action, actor="owner"):
        """Update one record and keep a matching audit event."""
        record_id = self._text(record_id, "record_id")
        data = self._load(business_id)
        for record in data[collection]:
            if record.get("id") != record_id:
                continue
            record.update(changes)
            record["updated_at"] = datetime.now(timezone.utc).isoformat()
            data["audit_events"].append(self._record(
                "audit_event", action=action, target_id=record_id,
                actor=self._text(actor, "actor"), outcome="recorded",
            ))
            self._save(business_id, data)
            return dict(record)
        raise ValueError(f"The requested {collection.replace('_', ' ')} record was not found.")

    def create_goal(self, business_id, title, metric, target, current=0, due_date=None):
        target, current = self._number(target, "target"), self._number(current, "current")
        record = self._record(
            "goal", title=self._text(title, "title"), metric=self._text(metric, "metric"),
            target=target, current=current,
            progress_percent=round(current / target * 100, 2) if target else 0.0,
            due_date=self._text(due_date, "due_date", False) or None,
            status="achieved" if target and current >= target else "active",
        )
        return self._append(business_id, "goals", record)

    def create_task(self, business_id, title, owner, priority="medium", due_date=None, source="chat"):
        priority = str(priority or "medium").casefold()
        if priority not in {"low", "medium", "high", "critical"}:
            raise ValueError("priority must be low, medium, high, or critical.")
        record = self._record(
            "task", title=self._text(title, "title"), owner=self._text(owner, "owner"),
            priority=priority, due_date=self._text(due_date, "due_date", False) or None,
            source=self._text(source, "source"), status="open",
        )
        return self._append(business_id, "tasks", record)

    def add_knowledge(self, business_id, title, content, source="owner", source_uri=None):
        source = self._text(source, "source")
        record = self._record(
            "knowledge", title=self._text(title, "title"), content=self._text(content, "content"),
            source=source, source_uri=self._text(source_uri, "source_uri", False) or None,
            verified_source=source not in {"aura_inference", "unknown"},
        )
        return self._append(business_id, "knowledge", record)

    def search_knowledge(self, business_id, query, limit=8):
        terms = set(self._text(query, "query").casefold().split())
        scored = []
        for item in self._load(business_id)["knowledge"]:
            searchable = f"{item.get('title', '')} {item.get('content', '')}".casefold()
            score = sum(term in searchable for term in terms)
            if score:
                scored.append((score, item.get("created_at", ""), item))
        scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
        results = [dict(row[2]) for row in scored[:max(1, min(int(limit), 20))]]
        return {"results": results, "count": len(results)}

    def create_risk(self, business_id, title, likelihood, impact, mitigation, owner):
        likelihood, impact = int(likelihood), int(impact)
        if not 1 <= likelihood <= 5 or not 1 <= impact <= 5:
            raise ValueError("likelihood and impact must be from 1 to 5.")
        record = self._record(
            "risk", title=self._text(title, "title"), likelihood=likelihood,
            impact=impact, score=likelihood * impact,
            mitigation=self._text(mitigation, "mitigation"), owner=self._text(owner, "owner"), status="open",
        )
        return self._append(business_id, "risks", record)

    def record_decision(self, business_id, decision, evidence, alternatives, owner, review_date=None):
        if isinstance(alternatives, str):
            alternatives = [part.strip() for part in alternatives.split("|") if part.strip()]
        record = self._record(
            "decision", decision=self._text(decision, "decision"),
            evidence=self._text(evidence, "evidence"), alternatives=list(alternatives or []),
            owner=self._text(owner, "owner"),
            review_date=self._text(review_date, "review_date", False) or None,
        )
        return self._append(business_id, "decisions", record)

    def record_inventory(self, business_id, item, quantity, reorder_level, unit="units"):
        quantity = self._number(quantity, "quantity", 0)
        reorder_level = self._number(reorder_level, "reorder_level", 0)
        record = self._record(
            "inventory_item", item=self._text(item, "item"), quantity=quantity,
            reorder_level=reorder_level, unit=self._text(unit, "unit"),
            stock_status="reorder" if quantity <= reorder_level else "sufficient",
        )
        return self._append(business_id, "inventory", record)

    def add_supplier(self, business_id, name, item, contact, lead_time_days, risk_notes=""):
        lead_time_days = int(lead_time_days)
        if lead_time_days < 0:
            raise ValueError("lead_time_days cannot be negative.")
        record = self._record(
            "supplier", name=self._text(name, "name"), item=self._text(item, "item"),
            contact=self._text(contact, "contact"), lead_time_days=lead_time_days,
            risk_notes=self._text(risk_notes, "risk_notes", False), status="active",
        )
        return self._append(business_id, "suppliers", record)

    def create_support_ticket(self, business_id, customer, issue, priority="medium", owner="Owner"):
        priority = str(priority or "medium").casefold()
        if priority not in {"low", "medium", "high", "critical"}:
            raise ValueError("Unsupported ticket priority.")
        record = self._record(
            "support_ticket", customer=self._text(customer, "customer"), issue=self._text(issue, "issue"),
            priority=priority, owner=self._text(owner, "owner"), status="open",
        )
        return self._append(business_id, "support_tickets", record)

    def record_expense(self, business_id, description, amount, currency, category, period):
        record = self._record(
            "expense", description=self._text(description, "description"),
            amount=self._number(amount, "amount", 0), currency=self._text(currency, "currency").upper(),
            category=self._text(category, "category"), period=self._text(period, "period"),
        )
        return self._append(business_id, "expenses", record)

    def create_experiment(self, business_id, name, hypothesis, metric, budget, duration_days, stop_condition):
        duration_days = int(duration_days)
        if duration_days < 1:
            raise ValueError("duration_days must be at least 1.")
        record = self._record(
            "growth_experiment", name=self._text(name, "name"),
            hypothesis=self._text(hypothesis, "hypothesis"), metric=self._text(metric, "metric"),
            budget=self._number(budget, "budget", 0), duration_days=duration_days,
            stop_condition=self._text(stop_condition, "stop_condition"), status="draft",
        )
        return self._append(business_id, "experiments", record)

    def update_goal_progress(self, business_id, goal_id, current, actor="owner"):
        """Record real progress against a goal and derive its status."""
        current = self._number(current, "current")
        data = self._load(business_id)
        goal = next((item for item in data["goals"] if item.get("id") == goal_id), None)
        if goal is None:
            raise ValueError("The requested goal record was not found.")
        target = float(goal.get("target", 0))
        progress = round(current / target * 100, 2) if target else 0.0
        return self._update_record(
            business_id, "goals", goal_id,
            {"current": current, "progress_percent": progress,
             "status": "achieved" if target and current >= target else "active"},
            "update_goal_progress", actor,
        )

    def complete_task(self, business_id, task_id, actor="owner"):
        """Mark a task complete without deleting its operating history."""
        return self._update_record(
            business_id, "tasks", task_id,
            {"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()},
            "complete_task", actor,
        )

    def reopen_task(self, business_id, task_id, actor="owner"):
        return self._update_record(
            business_id, "tasks", task_id,
            {"status": "open", "completed_at": None},
            "reopen_task", actor,
        )

    def resolve_risk(self, business_id, risk_id, resolution, actor="owner"):
        return self._update_record(
            business_id, "risks", risk_id,
            {"status": "resolved", "resolution": self._text(resolution, "resolution"),
             "resolved_at": datetime.now(timezone.utc).isoformat()},
            "resolve_risk", actor,
        )

    def adjust_inventory(self, business_id, inventory_id, quantity, reorder_level=None, actor="owner"):
        quantity = self._number(quantity, "quantity", 0)
        data = self._load(business_id)
        item = next((entry for entry in data["inventory"] if entry.get("id") == inventory_id), None)
        if item is None:
            raise ValueError("The requested inventory record was not found.")
        level = (
            self._number(reorder_level, "reorder_level", 0)
            if reorder_level is not None
            else float(item.get("reorder_level", 0))
        )
        return self._update_record(
            business_id, "inventory", inventory_id,
            {"quantity": quantity, "reorder_level": level,
             "stock_status": "reorder" if quantity <= level else "sufficient"},
            "adjust_inventory", actor,
        )

    def close_support_ticket(self, business_id, ticket_id, resolution, actor="owner"):
        return self._update_record(
            business_id, "support_tickets", ticket_id,
            {"status": "closed", "resolution": self._text(resolution, "resolution"),
             "closed_at": datetime.now(timezone.utc).isoformat()},
            "close_support_ticket", actor,
        )

    def update_experiment_status(self, business_id, experiment_id, status, result_note="", actor="owner"):
        status = self._text(status, "status").casefold()
        if status not in {"draft", "running", "completed", "stopped"}:
            raise ValueError("status must be draft, running, completed, or stopped.")
        return self._update_record(
            business_id, "experiments", experiment_id,
            {"status": status, "result_note": self._text(result_note, "result_note", False)},
            "update_experiment_status", actor,
        )

    def export_snapshot(self, business_id):
        """Return a JSON-ready copy of every command-centre collection."""
        data = self._load(business_id)
        return {
            "business_id": str(business_id),
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "collections": data,
        }

    @staticmethod
    def cash_runway(cash_balance, monthly_revenue, monthly_expenses):
        cash = BusinessCommandCenter._number(cash_balance, "cash_balance", 0)
        revenue = BusinessCommandCenter._number(monthly_revenue, "monthly_revenue", 0)
        expenses = BusinessCommandCenter._number(monthly_expenses, "monthly_expenses", 0)
        burn = expenses - revenue
        return {"cash_balance": cash, "monthly_net_burn": max(0.0, burn),
                "runway_months": None if burn <= 0 else round(cash / burn, 2),
                "cash_flow_positive": burn <= 0}

    @staticmethod
    def customer_lifetime_value(average_order_value, purchases_per_year, years, gross_margin_percent=100):
        order = BusinessCommandCenter._number(average_order_value, "average_order_value", 0)
        frequency = BusinessCommandCenter._number(purchases_per_year, "purchases_per_year", 0)
        lifetime = BusinessCommandCenter._number(years, "years", 0)
        margin = BusinessCommandCenter._number(gross_margin_percent, "gross_margin_percent", 0)
        if margin > 100:
            raise ValueError("gross_margin_percent cannot exceed 100.")
        revenue_ltv = order * frequency * lifetime
        return {"revenue_ltv": round(revenue_ltv, 2),
                "contribution_ltv": round(revenue_ltv * margin / 100, 2),
                "assumptions": {"average_order_value": order, "purchases_per_year": frequency,
                                "years": lifetime, "gross_margin_percent": margin}}

    @staticmethod
    def campaign_profitability(revenue, ad_spend, other_costs=0):
        revenue = BusinessCommandCenter._number(revenue, "revenue", 0)
        ad_spend = BusinessCommandCenter._number(ad_spend, "ad_spend", 0)
        other = BusinessCommandCenter._number(other_costs, "other_costs", 0)
        total_cost, profit = ad_spend + other, revenue - ad_spend - other
        return {"revenue": revenue, "total_cost": total_cost, "profit": profit,
                "return_on_total_cost_percent": None if not total_cost else round(profit / total_cost * 100, 2),
                "return_on_ad_spend": None if not ad_spend else round(revenue / ad_spend, 2)}

    @staticmethod
    def forecast_sales(history, periods=3):
        values = [BusinessCommandCenter._number(value, "history value", 0) for value in history]
        if len(values) < 2:
            raise ValueError("At least two historical values are required.")
        periods = int(periods)
        if not 1 <= periods <= 24:
            raise ValueError("periods must be from 1 to 24.")
        deltas = [b - a for a, b in zip(values, values[1:])]
        average_delta, current, forecast = sum(deltas) / len(deltas), values[-1], []
        for _ in range(periods):
            current = max(0.0, current + average_delta)
            forecast.append(round(current, 2))
        return {"method": "average_absolute_period_change", "historical_values": values,
                "average_change": round(average_delta, 2), "forecast": forecast,
                "warning": "Baseline scenario only; external shocks and seasonality are not modeled."}

    def executive_briefing(self, business_id, operations_dashboard):
        data, priorities = self._load(business_id), []
        pending = len(operations_dashboard.get("pending_approvals", []))
        hot = operations_dashboard.get("lead_pipeline", {}).get("hot", 0)
        if pending:
            priorities.append(f"Review {pending} external action(s) awaiting owner approval.")
        if hot:
            priorities.append(f"Review {hot} hot lead(s).")
        urgent = sum(i.get("status") == "open" and i.get("priority") in {"critical", "high"} for i in data["tasks"])
        risks = sum(i.get("status") == "open" and i.get("score", 0) >= 15 for i in data["risks"])
        low_stock = sum(i.get("stock_status") == "reorder" for i in data["inventory"])
        if urgent:
            priorities.append(f"Address {urgent} high-priority open task(s).")
        if risks:
            priorities.append(f"Review {risks} high-scoring business risk(s).")
        if low_stock:
            priorities.append(f"Review {low_stock} inventory item(s) at reorder level.")
        if not operations_dashboard.get("metrics"):
            priorities.append("Record a verified reporting period before relying on performance analysis.")
        if not priorities:
            priorities.append("No deterministic exception is active; review the next business goal.")
        return {"generated_at": datetime.now(timezone.utc).isoformat(), "priorities": priorities,
                "counts": self.dashboard(business_id)["counts"],
                "data_basis": "Recorded AURA business data only."}

    def dashboard(self, business_id):
        data = self._load(business_id)
        return {"counts": {key: len(value) for key, value in data.items()},
                "goals": data["goals"],
                "open_tasks": [i for i in data["tasks"] if i.get("status") == "open"],
                "high_risks": sorted([i for i in data["risks"] if i.get("status") == "open"], key=lambda i: i.get("score", 0), reverse=True),
                "low_stock": [i for i in data["inventory"] if i.get("stock_status") == "reorder"],
                "open_tickets": [i for i in data["support_tickets"] if i.get("status") == "open"],
                "experiments": data["experiments"], "recent_audit": list(reversed(data["audit_events"][-20:]))}
