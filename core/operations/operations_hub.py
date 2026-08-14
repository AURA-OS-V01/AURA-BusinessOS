"""Persistent chat-native workflows and approval queue."""

from __future__ import annotations

import csv
import io
import json
import uuid

from datetime import datetime, timezone
from itertools import combinations
from math import isfinite
from pathlib import Path

from core.integrations import GmailConnector, WhatsAppConnector
from core.platform import IntegrationRegistry


class OperationsHub:
    COLLECTIONS = (
        "leads", "assets", "customers", "actions", "alerts", "metrics",
        "department_updates",
    )

    def __init__(self, storage_dir="aura_platform/operations", whatsapp=None, gmail=None, integration_registry=None):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.whatsapp = whatsapp or WhatsAppConnector()
        self.gmail = gmail or GmailConnector()
        self.integration_registry = integration_registry or IntegrationRegistry()

    def _path(self, business_id):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in business_id)
        return self.storage_dir / f"{safe}.json"

    def _load(self, business_id):
        path = self._path(business_id)
        if not path.exists():
            return {key: [] for key in self.COLLECTIONS}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        return {
            key: list(data.get(key, []))
            for key in self.COLLECTIONS
        }

    def _save(self, business_id, data):
        path = self._path(business_id)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _record(kind, **fields):
        return {
            "id": str(uuid.uuid4()),
            "kind": kind,
            "created_at": datetime.now(timezone.utc).isoformat(),
            **fields,
        }

    def route_lead(self, business_id, name, contact, need, urgency, budget_fit, source):
        urgency = int(urgency)
        budget_fit = int(budget_fit)
        if not 1 <= urgency <= 5 or not 1 <= budget_fit <= 5:
            raise ValueError("urgency and budget_fit must be from 1 to 5.")
        score = urgency + budget_fit
        priority = "hot" if score >= 8 else "warm" if score >= 5 else "nurture"
        route = "immediate_owner_review" if priority == "hot" else "standard_follow_up"
        lead = self._record(
            "lead", name=name, contact=contact, need=need, source=source,
            urgency=urgency, budget_fit=budget_fit, score=score,
            priority=priority, route=route, status="new",
        )
        data = self._load(business_id)
        data["leads"].append(lead)
        self._save(business_id, data)
        return lead

    def queue_message(self, business_id, channel, recipient, message, subject=None, scheduled_for=None):
        channel = str(channel).casefold()
        if channel not in {"whatsapp", "gmail"}:
            raise ValueError("channel must be whatsapp or gmail.")
        action = self._record(
            "external_message", channel=channel, recipient=recipient,
            subject=subject, message=message, scheduled_for=scheduled_for,
            approval_status="pending", delivery_status="queued",
        )
        data = self._load(business_id)
        data["actions"].append(action)
        self._save(business_id, data)
        return action

    def approve_and_send(self, business_id, action_id):
        data = self._load(business_id)
        action = next((item for item in data["actions"] if item["id"] == action_id), None)
        if not action:
            return {"sent": False, "reason": "Action not found."}
        if action.get("kind") != "external_message":
            return {"sent": False, "reason": "Action cannot be sent."}
        action["approval_status"] = "approved"
        if action["channel"] == "whatsapp":
            provider = self.whatsapp.send_text(action["recipient"], action["message"])
        else:
            provider = self.gmail.send_email(
                action["recipient"], action.get("subject") or "Message from AURA",
                action["message"],
            )
        action["delivery_status"] = "sent"
        action["sent_at"] = datetime.now(timezone.utc).isoformat()
        self._save(business_id, data)
        return {"sent": True, "action": action, "provider": provider}

    def approve_action(self, business_id, action_id, owner_id=None):
        """Approve a queued message without sending it early."""
        data = self._load(business_id)
        action = next((item for item in data["actions"] if item["id"] == action_id), None)
        if not action:
            return {"approved": False, "reason": "Action not found."}
        action["approval_status"] = "approved"
        action["approved_at"] = datetime.now(timezone.utc).isoformat()
        action["approved_by"] = owner_id or "authenticated_owner"
        self._save(business_id, data)
        return {"approved": True, "action": action}

    def reject_action(self, business_id, action_id, owner_id=None):
        data = self._load(business_id)
        action = next((item for item in data["actions"] if item["id"] == action_id), None)
        if not action:
            return {"rejected": False, "reason": "Action not found."}
        if action.get("approval_status") != "pending":
            return {"rejected": False, "reason": "Action is already resolved."}
        action["approval_status"] = "rejected"
        action["delivery_status"] = "cancelled"
        action["rejected_at"] = datetime.now(timezone.utc).isoformat()
        action["rejected_by"] = owner_id or "authenticated_owner"
        self._save(business_id, data)
        return {"rejected": True, "action": action}

    def run_due_approved_actions(self, business_id):
        """Send approved messages whose scheduled time has arrived."""
        data = self._load(business_id)
        now = datetime.now(timezone.utc)
        action_ids = []
        for action in data["actions"]:
            if action.get("approval_status") != "approved" or action.get("delivery_status") != "queued":
                continue
            scheduled = action.get("scheduled_for")
            if scheduled:
                try:
                    if datetime.fromisoformat(scheduled.replace("Z", "+00:00")) > now:
                        continue
                except ValueError:
                    continue
            action_ids.append(action["id"])
        results = []
        for action_id in action_ids[:20]:
            try:
                results.append(self.approve_and_send(business_id, action_id))
            except Exception as exc:
                results.append({"sent": False, "action_id": action_id, "reason": str(exc)})
        return {"count": len(results), "results": results}

    def save_asset(self, business_id, asset_type, title, content, metadata=None):
        asset = self._record(
            "asset", asset_type=asset_type, title=title, content=content,
            metadata=metadata or {}, status="draft",
        )
        data = self._load(business_id)
        data["assets"].append(asset)
        self._save(business_id, data)
        return asset

    def optimise_ad(self, impressions, clicks, spend, conversions):
        impressions, clicks = int(impressions), int(clicks)
        spend, conversions = float(spend), int(conversions)
        if min(impressions, clicks, spend, conversions) < 0 or clicks > impressions:
            raise ValueError("Invalid advertising metrics.")
        ctr = (clicks / impressions * 100) if impressions else 0
        cpc = (spend / clicks) if clicks else None
        cpa = (spend / conversions) if conversions else None
        recommendations = []
        if impressions and ctr < 1:
            recommendations.append("Test a stronger hook and clearer first-frame benefit.")
        if clicks and conversions == 0:
            recommendations.append("Check landing-page and offer alignment before increasing spend.")
        if not recommendations:
            recommendations.append("Create one controlled creative variant and compare it against the current ad.")
        return {"ctr_percent": round(ctr, 2), "cpc": None if cpc is None else round(cpc, 2),
                "cpa": None if cpa is None else round(cpa, 2), "recommendations": recommendations}

    def extract_data(self, raw_data, format):
        format = str(format).casefold()
        if format == "json":
            parsed = json.loads(raw_data)
            rows = parsed if isinstance(parsed, list) else [parsed]
        elif format == "csv":
            rows = list(csv.DictReader(io.StringIO(raw_data)))
        else:
            raise ValueError("format must be csv or json.")
        fields = sorted({key for row in rows if isinstance(row, dict) for key in row})
        return {"row_count": len(rows), "fields": fields, "rows": rows[:100]}

    def onboard_customer(self, business_id, customer_name, contact, product, owner):
        customer = self._record(
            "customer", customer_name=customer_name, contact=contact,
            product=product, owner=owner, status="onboarding",
            checklist=[
                {"task": "Confirm scope and success outcome", "done": False},
                {"task": "Collect required customer information", "done": False},
                {"task": "Confirm delivery timeline and communication channel", "done": False},
                {"task": "Schedule first progress review", "done": False},
            ],
        )
        data = self._load(business_id)
        data["customers"].append(customer)
        self._save(business_id, data)
        return customer

    def create_alert(self, business_id, name, condition, channel, recipient):
        normalized = tuple(
            str(value or "").strip().casefold()
            for value in (name, condition, channel, recipient)
        )
        data = self._load(business_id)
        for existing in data["alerts"]:
            existing_key = tuple(
                str(existing.get(key) or "").strip().casefold()
                for key in ("name", "condition", "channel", "recipient")
            )
            if existing.get("status") == "active" and existing_key == normalized:
                return {**existing, "deduplicated": True}
        alert = self._record(
            "alert", name=name, condition=condition, channel=channel,
            recipient=recipient, status="active",
            approval_required=str(channel).casefold() in {"whatsapp", "gmail"},
        )
        data["alerts"].append(alert)
        self._save(business_id, data)
        return alert

    def record_department_update(
        self,
        business_id,
        department,
        period,
        metrics,
        notes="",
        source="owner",
    ):
        department = str(department or "").strip().casefold()
        allowed = {"finance", "operations", "marketing", "sales", "customer_success"}
        if department not in allowed:
            raise ValueError("Unsupported business department.")
        if isinstance(metrics, str):
            metrics = json.loads(metrics)
        if not isinstance(metrics, dict) or not metrics:
            raise ValueError("Department metrics must be a non-empty object.")
        cleaned = {}
        for key, value in metrics.items():
            number = float(value)
            if not isfinite(number):
                raise ValueError("Department metrics must be finite numbers.")
            cleaned[str(key).strip()] = number
        update = self._record(
            "department_update",
            department=department,
            period=str(period or "").strip(),
            metrics=cleaned,
            notes=str(notes or "").strip(),
            source=str(source or "owner").strip(),
            verified_input=True,
        )
        data = self._load(business_id)
        data["department_updates"].append(update)
        self._save(business_id, data)
        return update

    def growth_recommendations(self, business_id):
        dashboard = self.dashboard(business_id)
        metrics = dashboard["metrics"]
        recommendations = []
        if not metrics:
            recommendations.append({
                "priority": "high",
                "title": "Record a verified reporting period",
                "reason": "No business performance period is available.",
                "evidence": {"recorded_periods": 0},
            })
        else:
            latest = metrics[-1]
            if latest.get("net_profit", 0) < 0:
                recommendations.append({
                    "priority": "critical",
                    "title": "Review the loss before increasing spend",
                    "reason": "The latest verified period has negative net profit.",
                    "evidence": {"period": latest.get("period"), "net_profit": latest.get("net_profit")},
                })
            if latest.get("leads_generated", 0) >= 10 and latest.get("conversion_rate", 0) < 10:
                recommendations.append({
                    "priority": "high",
                    "title": "Investigate lead conversion",
                    "reason": "The latest verified conversion rate is below 10% with at least 10 leads.",
                    "evidence": {
                        "period": latest.get("period"),
                        "leads": latest.get("leads_generated"),
                        "conversion_rate": latest.get("conversion_rate"),
                    },
                })
        hot = dashboard["lead_pipeline"]["hot"]
        if hot:
            recommendations.append({
                "priority": "high",
                "title": "Review hot leads",
                "reason": "High-priority leads are waiting for owner review.",
                "evidence": {"hot_leads": hot},
            })
        if not recommendations:
            recommendations.append({
                "priority": "medium",
                "title": "Run one controlled growth experiment",
                "reason": "No critical deterministic growth condition is currently triggered.",
                "evidence": {"recorded_periods": len(metrics)},
            })
        return {"recommendations": recommendations, "count": len(recommendations)}

    def evaluate_proactive_alerts(self, business_id):
        data = self._load(business_id)
        if not data["metrics"]:
            return {"created": [], "count": 0, "reason": "No verified metrics."}
        latest = data["metrics"][-1]
        conditions = []
        if latest.get("net_profit", 0) < 0:
            conditions.append((
                "Negative net profit",
                f"net_profit < 0 for {latest.get('period')}",
            ))
        if latest.get("leads_generated", 0) >= 10 and latest.get("conversion_rate", 0) < 10:
            conditions.append((
                "Low lead conversion",
                f"conversion_rate < 10 for {latest.get('period')}",
            ))
        alerts = [
            self.create_alert(business_id, name, condition, "internal", "owner")
            for name, condition in conditions
        ]
        return {
            "created": [item for item in alerts if not item.get("deduplicated")],
            "deduplicated": [item for item in alerts if item.get("deduplicated")],
            "count": len(alerts),
        }

    def analyse_bundle_opportunities(self, business_id, raw_data, format):
        extracted = self.extract_data(raw_data, format)
        orders = {}
        for row in extracted["rows"]:
            order_id = str(row.get("order_id") or "").strip()
            item = str(row.get("item") or "").strip()
            if not order_id or not item:
                raise ValueError("Bundle analysis requires order_id and item fields.")
            orders.setdefault(order_id, set()).add(item)
        pair_counts = {}
        for items in orders.values():
            for pair in combinations(sorted(items), 2):
                pair_counts[pair] = pair_counts.get(pair, 0) + 1
        ranked = [
            {
                "items": list(pair),
                "orders_together": count,
                "support_percent": round(count / len(orders) * 100, 2) if orders else 0,
            }
            for pair, count in sorted(
                pair_counts.items(), key=lambda item: (-item[1], item[0])
            )
        ]
        result = {"order_count": len(orders), "bundle_candidates": ranked[:20]}
        self.save_asset(
            business_id,
            "bundle_analysis",
            "Bundle opportunity analysis",
            json.dumps(result, indent=2),
            {"source_rows": extracted["row_count"]},
        )
        return result

    def analyse_innovation_opportunity(
        self,
        business_id,
        name,
        customer_problem,
        evidence,
        strategic_fit,
        feasibility,
        differentiation,
    ):
        ratings = {
            "strategic_fit": int(strategic_fit),
            "feasibility": int(feasibility),
            "differentiation": int(differentiation),
        }
        if any(not 1 <= value <= 5 for value in ratings.values()):
            raise ValueError("Innovation ratings must be from 1 to 5.")
        if not str(evidence or "").strip():
            raise ValueError("Innovation analysis requires real evidence or observations.")
        score = round(sum(ratings.values()) / 15 * 100)
        band = "test" if score >= 70 else "investigate" if score >= 45 else "defer"
        result = {
            "name": str(name).strip(),
            "customer_problem": str(customer_problem).strip(),
            "evidence": str(evidence).strip(),
            "ratings": ratings,
            "score": score,
            "decision_band": band,
            "next_step": (
                "Design a small measurable customer test."
                if band == "test" else
                "Collect stronger customer and feasibility evidence."
                if band == "investigate" else
                "Do not allocate major resources until the evidence improves."
            ),
        }
        self.save_asset(
            business_id,
            "innovation_analysis",
            result["name"] or "Innovation opportunity",
            json.dumps(result, indent=2),
        )
        return result

    def record_metrics(
        self, business_id, period, currency, revenue, expenses,
        customer_count, leads_generated, conversions,
    ):
        revenue, expenses = float(revenue), float(expenses)
        customer_count = int(customer_count)
        leads_generated, conversions = int(leads_generated), int(conversions)
        if min(revenue, expenses, customer_count, leads_generated, conversions) < 0:
            raise ValueError("Business metrics cannot be negative.")
        if conversions > leads_generated:
            raise ValueError("Conversions cannot exceed leads generated.")
        metric = self._record(
            "metric", period=str(period).strip(), currency=str(currency).strip().upper(),
            revenue=revenue, expenses=expenses, net_profit=revenue - expenses,
            customer_count=customer_count, leads_generated=leads_generated,
            conversions=conversions,
            conversion_rate=round((conversions / leads_generated * 100), 2) if leads_generated else 0.0,
        )
        data = self._load(business_id)
        data["metrics"].append(metric)
        self._save(business_id, data)
        return metric

    def dashboard(self, business_id):
        data = self._load(business_id)
        activities = sorted(
            [item for values in data.values() for item in values],
            key=lambda item: item.get("created_at", ""), reverse=True,
        )
        lead_pipeline = {
            priority: sum(item.get("priority") == priority for item in data["leads"])
            for priority in ("hot", "warm", "nurture")
        }
        asset_types = {}
        for item in data["assets"]:
            asset_type = item.get("asset_type", "other")
            asset_types[asset_type] = asset_types.get(asset_type, 0) + 1
        return {
            "counts": {key: len(value) for key, value in data.items()},
            "pending_approvals": [
                item for item in data["actions"]
                if item.get("approval_status") == "pending"
            ],
            "integrations": self.integration_registry.statuses(),
            "lead_pipeline": lead_pipeline,
            "asset_types": asset_types,
            "metrics": data["metrics"],
            "department_updates": data["department_updates"],
            "latest_department_updates": {
                department: next(
                    (
                        item for item in reversed(data["department_updates"])
                        if item.get("department") == department
                    ),
                    None,
                )
                for department in ("finance", "operations", "marketing", "sales", "customer_success")
            },
            "recent_activity": activities[:10],
        }
