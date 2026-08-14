
from __future__ import annotations

from typing import Any, Dict
from pathlib import Path
from datetime import datetime

from core.memory.business_memory import BusinessMemory

from core.memory.vector_memory import VectorBusinessMemory

from core.automation import (
    AutomationApprovalManager,
    AutomationChangeRequestStore,
    AutomationStore,
)
from core.operations import OperationsHub
from core.research import GroundedMarketResearch
from core.business.command_center import BusinessCommandCenter
from core.platform import IntegrationRegistry, capability_catalog, capability_summary

from core.business.startup_toolkit import (
    build_customer_interview_questions,
    build_launch_plan,
    build_offer_statement,
    build_startup_roadmap,
    calculate_unit_economics,
    calculate_validation_score,
    roadmap_progress,
)

from core.user.user_profile_store import AURAUserProfileStore

class AURAToolRegistry:

    """

    Central business-intelligence tool layer for AURA.

    These tools are deterministic where possible.

    Gemini interprets their results; it does not invent them.

    """

    def __init__(
        self,
        business,
        user_profile=None,
        profile_store=None,
        automation_store=None,
        automation_request_store=None,
        operations_hub=None,
        research_service=None,
        command_center=None,
    ):

        self.business = business

        self.business_memory = BusinessMemory()

        self.vector_memory = VectorBusinessMemory()

        self.user_profile = user_profile

        self.profile_store = profile_store or AURAUserProfileStore()

        self.automation_store = automation_store or AutomationStore()
        if automation_request_store is None:
            automation_request_store = AutomationChangeRequestStore(
                Path(self.automation_store.storage_dir).parent / "automation_approvals"
            )
        self.automation_approval_manager = AutomationApprovalManager(
            automation_store=self.automation_store,
            request_store=automation_request_store,
        )
        self.operations_hub = operations_hub or OperationsHub()
        self.research_service = research_service
        if command_center is None:
            operations_parent = Path(self.operations_hub.storage_dir).parent
            command_center = BusinessCommandCenter(operations_parent / "command_center")
        self.command_center = command_center

    def _save_startup_output(self, section: str, value: object) -> bool:
        profile = self.user_profile
        if profile is None or getattr(profile, "purpose", None) != "start_business":
            return False
        context = dict(getattr(profile, "onboarding_context", {}) or {})
        workspace = context.get("startup_workspace", {})
        workspace = dict(workspace) if isinstance(workspace, dict) else {}
        workspace[section] = value
        context["startup_workspace"] = workspace
        profile.onboarding_context = context
        self.profile_store.save(profile)
        return True

    def _sync_business_from_operations(self) -> bool:
        """Mirror verified reporting periods into the in-memory business model."""

        metrics = self.operations_hub.dashboard(self.business.id).get("metrics", [])
        if not metrics:
            return False
        latest = metrics[-1]
        self.business.update_metrics_from_source({
            "revenue": latest.get("revenue", 0),
            "expenses": latest.get("expenses", 0),
            "customer_count": latest.get("customer_count", 0),
        })
        from core.business.business_entity import BusinessMetricSnapshot

        history = []
        for item in metrics:
            recorded_at = item.get("created_at")
            try:
                recorded_at = datetime.fromisoformat(recorded_at) if recorded_at else datetime.now()
            except (TypeError, ValueError):
                recorded_at = datetime.now()
            history.append(BusinessMetricSnapshot(
                recorded_at=recorded_at,
                revenue=item.get("revenue", 0),
                expenses=item.get("expenses", 0),
                customer_count=item.get("customer_count", 0),
                retention_rate=item.get("retention_rate", 0),
                cash_runway_months=item.get("cash_runway_months", 0),
            ))
        self.business.metric_history = history
        return True

    # =========================================================

    # BUSINESS MEMORY

    # =========================================================

    def store_business_memory(

        self,

        insight: str,

    ) -> Dict[str, Any]:

        """Store a durable business fact, lesson, or operational insight."""

        insight = insight.strip()

        if not insight:

            return {

                "stored": False,

                "reason": "Memory cannot be empty.",

            }

        self.business_memory.store(

            self.business.id,

            insight,

        )

        self.vector_memory.store(

            self.business.id,

            insight,

            metadata={

                "source": "aura_chat",

                "business_id": self.business.id,

            },

        )

        return {

            "stored": True,

            "memory": insight,

        }

    def search_business_memory(

        self,

        query: str,

        limit: int = 5,

    ) -> Dict[str, Any]:

        """Semantically search durable memory for relevant business context."""

        memories = self.vector_memory.semantic_search(

            self.business.id,

            query,

            n_results=limit,

        )

        return {

            "query": query,

            "memories": memories,

            "count": len(memories),

        }

    def delete_business_memory(

        self,

        insight: str,

    ) -> Dict[str, Any]:

        """Delete a durable business memory from all memory stores."""

        insight = insight.strip()

        if not insight:

            return {

                "deleted": False,

                "reason": "Memory cannot be empty.",

            }

        file_deleted = self.business_memory.delete(

            self.business.id,

            insight,

        )

        vector_deleted = self.vector_memory.delete(

            self.business.id,

            insight,

        )

        return {

            "deleted": (

                file_deleted or vector_deleted

            ),

            "memory": insight,

            "file_deleted": file_deleted,

            "vector_deleted": vector_deleted,

        }

    def update_business_memory(

        self,

        old_insight: str,

        new_insight: str,

    ) -> Dict[str, Any]:

        """Replace a durable business memory in all memory stores."""

        old_insight = old_insight.strip()

        new_insight = new_insight.strip()

        if not old_insight or not new_insight:

            return {

                "updated": False,

                "reason": "Old and new memory cannot be empty.",

            }

        file_updated = self.business_memory.update(

            self.business.id,

            old_insight,

            new_insight,

        )

        vector_updated = self.vector_memory.update(

            self.business.id,

            old_insight,

            new_insight,

        )

        return {

            "updated": (

                file_updated or vector_updated

            ),

            "old_memory": old_insight,

            "new_memory": new_insight,

            "file_updated": file_updated,

            "vector_updated": vector_updated,

        }

    def get_recent_business_memories(

        self,

        limit: int = 5,

    ) -> Dict[str, Any]:

        """Return recently stored durable business memories."""

        memories = self.business_memory.retrieve(

            self.business.id,

            limit=limit,

        )

        return {

            "memories": memories,

            "count": len(memories),

        }

    # =========================================================

    # BUSINESS OVERVIEW

    # =========================================================

    def get_business_overview(self) -> Dict[str, Any]:

        """Return authoritative current business information."""

        self._sync_business_from_operations()
        metrics = self.business.metrics

        return {

            "business": {

                "id": self.business.id,

                "name": self.business.name,

                "industry": self.business.industry,

                "location": self.business.location,

                "stage": self.business.stage,

                "goals": list(self.business.goals),

            },

            "metrics": metrics.model_dump(),

            "derived": {

                "net_profit": metrics.net_profit,

                "profit_margin": metrics.profit_margin,

            },

        }

    # =========================================================

    # HEALTH

    # =========================================================

    def get_business_health(self) -> Dict[str, Any]:

        """Return the deterministic business health assessment."""

        from core.business.business_health import (

            BusinessHealthEngine,

        )

        self._sync_business_from_operations()
        engine = BusinessHealthEngine()

        return engine.calculate_health_score(

            self.business.metrics

        )

    # =========================================================

    # TRENDS

    # =========================================================

    def get_business_trends(self) -> Dict[str, Any]:

        """Return historical business trends and growth rates."""

        self._sync_business_from_operations()
        return {

            "revenue_growth_rate":

                self.business.revenue_growth_rate(),

            "expense_growth_rate":

                self.business.expense_growth_rate(),

            "customer_growth_rate":

                self.business.customer_growth_rate(),

            "history": [

                snapshot.model_dump()

                for snapshot

                in self.business.metric_history

            ],

        }

    # =========================================================

    # RECOMMENDATIONS

    # =========================================================

    def get_business_recommendations(

        self,

    ) -> Dict[str, Any]:

        """Return evidence-based deterministic recommendations."""

        from core.business.recommendations.business_recommendation_engine import (

            BusinessRecommendationEngine,

        )

        health = self.get_business_health()

        engine = BusinessRecommendationEngine()

        recommendations = engine.generate(

            self.business,

            health,

        )

        return {

            "recommendations": recommendations,

        }

    # =========================================================

    # COMPLETE INTELLIGENCE

    # =========================================================

    def get_business_intelligence(

        self,

    ) -> Dict[str, Any]:

        """

        Return a complete business intelligence snapshot.

        This is useful when the user asks broad questions such as:

        "How is my business doing?"

        "Give me a business update."

        "What's going on with the company?"

        """

        return {

            "overview":

                self.get_business_overview(),

            "health":

                self.get_business_health(),

            "trends":

                self.get_business_trends(),

            "recommendations":

                self.get_business_recommendations(),

        }

    # =========================================================
    # CHAT-NATIVE STARTUP TOOLS
    # =========================================================

    def validate_startup_idea(
        self,
        business_idea: str,
        target_customer: str,
        problem_clarity: int,
        customer_clarity: int,
        urgency: int,
        willingness_to_pay: int,
        customer_access: int,
    ) -> Dict[str, Any]:
        result = calculate_validation_score(
            problem_clarity=problem_clarity,
            customer_clarity=customer_clarity,
            urgency=urgency,
            willingness_to_pay=willingness_to_pay,
            customer_access=customer_access,
        )
        questions = build_customer_interview_questions(
            business_idea,
            target_customer,
        )
        output = {
            "business_idea": business_idea.strip(),
            "target_customer": target_customer.strip(),
            "ratings": {
                "problem_clarity": problem_clarity,
                "customer_clarity": customer_clarity,
                "urgency": urgency,
                "willingness_to_pay": willingness_to_pay,
                "customer_access": customer_access,
            },
            "result": result.to_dict(),
            "interview_questions": list(questions),
        }
        output["saved_to_startup_workspace"] = self._save_startup_output(
            "idea_validation",
            output,
        )
        return output

    def build_startup_offer(
        self,
        target_customer: str,
        problem: str,
        solution: str,
        outcome: str,
    ) -> Dict[str, Any]:
        statement = build_offer_statement(
            target_customer=target_customer,
            problem=problem,
            solution=solution,
            outcome=outcome,
        )
        output = {
            "target_customer": target_customer.strip(),
            "problem": problem.strip(),
            "solution": solution.strip(),
            "outcome": outcome.strip(),
            "statement": statement,
        }
        output["saved_to_startup_workspace"] = self._save_startup_output(
            "offer",
            output,
        )
        return output

    def calculate_startup_pricing(
        self,
        currency: str,
        selling_price: float,
        variable_cost: float,
        monthly_fixed_cost: float = 0.0,
        expected_monthly_sales: int = 0,
    ) -> Dict[str, Any]:
        result = calculate_unit_economics(
            selling_price=selling_price,
            variable_cost=variable_cost,
            monthly_fixed_cost=monthly_fixed_cost,
            expected_monthly_sales=expected_monthly_sales,
        )
        output = {
            "currency": str(currency or "USD").strip().upper(),
            "result": result.to_dict(),
        }
        output["saved_to_startup_workspace"] = self._save_startup_output(
            "pricing",
            output,
        )
        return output

    def build_startup_launch_plan(
        self,
        goal: str,
        audience: str,
        channel: str,
        weekly_outreach: int,
        weeks: int,
    ) -> Dict[str, Any]:
        output = build_launch_plan(
            goal=goal,
            audience=audience,
            channel=channel,
            weekly_outreach=weekly_outreach,
            weeks=weeks,
        ).to_dict()
        output["saved_to_startup_workspace"] = self._save_startup_output(
            "launch_plan",
            output,
        )
        return output

    def get_startup_progress(self) -> Dict[str, Any]:
        profile = self.user_profile
        if profile is None:
            return {"available": False, "reason": "No authenticated profile."}
        context = dict(getattr(profile, "onboarding_context", {}) or {})
        workspace = context.get("startup_workspace", {})
        workspace = workspace if isinstance(workspace, dict) else {}
        roadmap = build_startup_roadmap(context)
        completed_ids = workspace.get("roadmap_completed", [])
        completed_ids = completed_ids if isinstance(completed_ids, list) else []
        completed, total, percent = roadmap_progress(completed_ids, roadmap)
        return {
            "available": True,
            "stage": context.get("stage", "Just exploring"),
            "progress": {
                "completed": completed,
                "total": total,
                "percent": percent,
            },
            "saved_outputs": {
                key: key in workspace
                for key in ("idea_validation", "offer", "pricing", "launch_plan")
            },
            "roadmap": [
                {
                    "task_id": item.task_id,
                    "phase": item.phase,
                    "title": item.title,
                    "detail": item.detail,
                    "completed": item.task_id in completed_ids,
                }
                for item in roadmap
            ],
        }

    def research_market_with_google(self, query: str) -> Dict[str, Any]:
        context = dict(getattr(self.user_profile, "onboarding_context", {}) or {})
        business_context = " | ".join(
            f"{key}: {value}"
            for key, value in {
                "business": context.get("business_name") or context.get("business_idea") or self.business.name,
                "industry": context.get("industry") or self.business.industry,
                "location": context.get("location") or self.business.location,
                "stage": context.get("stage") or self.business.stage,
            }.items()
            if value
        )
        service = self.research_service or GroundedMarketResearch()
        return service.research(query, business_context=business_context)

    # =========================================================
    # AUTOMATIONS
    # =========================================================

    def create_business_automation(
        self,
        name: str,
        action_type: str,
        instructions: str,
        frequency: str,
        time_of_day: str = "09:00",
        day_of_week: str = None,
    ) -> Dict[str, Any]:
        return self.automation_store.create(
            business_id=self.business.id,
            name=name,
            action_type=action_type,
            instructions=instructions,
            frequency=frequency,
            time_of_day=time_of_day,
            day_of_week=day_of_week,
        )

    def list_business_automations(self) -> Dict[str, Any]:
        records = self.automation_store.list(self.business.id)
        return {"automations": records, "count": len(records)}

    def propose_business_automation_change(
        self,
        change_type: str,
        reason: str,
        automation_id: str = None,
        name: str = None,
        action_type: str = None,
        instructions: str = None,
        frequency: str = None,
        time_of_day: str = None,
        day_of_week: str = None,
    ) -> Dict[str, Any]:
        """Create a pending request; this method never changes an automation."""

        payload = {
            key: value
            for key, value in {
                "name": name,
                "action_type": action_type,
                "instructions": instructions,
                "frequency": frequency,
                "time_of_day": time_of_day,
                "day_of_week": day_of_week,
            }.items()
            if value is not None
        }
        request = self.automation_approval_manager.propose(
            business_id=self.business.id,
            change_type=change_type,
            automation_id=automation_id,
            payload=payload,
            reason=reason,
            proposed_by="aura_chat",
        )
        return {
            "change_request": request,
            "owner_approval_required": True,
            "automation_changed": False,
            "next_step": "The owner must approve or reject this request on the Automations page.",
        }

    def list_automation_change_requests(self) -> Dict[str, Any]:
        records = self.automation_approval_manager.request_store.list(
            self.business.id,
            status="pending",
        )
        return {"change_requests": records, "count": len(records)}

    def pause_business_automation(self, automation_id: str) -> Dict[str, Any]:
        changed = self.automation_store.set_status(
            self.business.id,
            automation_id,
            "paused",
        )
        return {"updated": changed, "automation_id": automation_id, "status": "paused"}

    def resume_business_automation(self, automation_id: str) -> Dict[str, Any]:
        changed = self.automation_store.set_status(
            self.business.id,
            automation_id,
            "active",
        )
        return {"updated": changed, "automation_id": automation_id, "status": "active"}

    def run_business_automation(self, automation_id: str) -> Dict[str, Any]:
        record = self.automation_store.get(self.business.id, automation_id)
        if record is None:
            return {"ran": False, "reason": "Automation not found."}
        if record.get("status") != "active":
            return {"ran": False, "reason": "Automation is paused."}
        action_type = record.get("action_type")
        if action_type == "startup_progress_review":
            result = self.get_startup_progress()
        elif action_type == "business_health_review":
            result = self.get_business_health()
        elif action_type == "memory_summary":
            result = self.get_recent_business_memories(limit=10)
        elif action_type == "reminder":
            result = {"reminder": record.get("instructions")}
        else:
            return {"ran": False, "reason": "Unsupported automation action."}
        updated = self.automation_store.mark_run(
            self.business.id,
            automation_id,
            result=result,
        )
        return {"ran": True, "automation": updated, "result": result}

    def run_due_business_automations(self) -> Dict[str, Any]:
        due = self.automation_store.due(self.business.id)
        runs = [
            self.run_business_automation(item["id"])
            for item in due[:20]
        ]
        return {"runs": runs, "count": len(runs)}

    # CHAT-NATIVE OPERATIONS
    def route_incoming_lead(self, name, contact, need, urgency, budget_fit, source="chat"):
        return self.operations_hub.route_lead(self.business.id, name, contact, need, urgency, budget_fit, source)

    def schedule_customer_follow_up(self, channel, recipient, message, subject=None, scheduled_for=None):
        return self.operations_hub.queue_message(self.business.id, channel, recipient, message, subject, scheduled_for)

    def approve_external_action(self, action_id):
        return self.operations_hub.approve_action(self.business.id, action_id)

    def save_generated_content(self, content_type, title, audience, goal, content):
        return self.operations_hub.save_asset(self.business.id, "content", title, content, {"content_type": content_type, "audience": audience, "goal": goal})

    def analyse_ad_creative(self, impressions, clicks, spend, conversions):
        return self.operations_hub.optimise_ad(impressions, clicks, spend, conversions)

    def generate_business_report(self, title, period, report_content):
        return self.operations_hub.save_asset(self.business.id, "report", title, report_content, {"period": period})

    def extract_business_data(self, raw_data, format):
        return self.operations_hub.extract_data(raw_data, format)

    def start_customer_onboarding(self, customer_name, contact, product, owner):
        return self.operations_hub.onboard_customer(self.business.id, customer_name, contact, product, owner)

    def save_business_proposal(self, title, client_name, problem, solution, scope, price, proposal_content):
        return self.operations_hub.save_asset(self.business.id, "proposal", title, proposal_content, {"client_name": client_name, "problem": problem, "solution": solution, "scope": scope, "price": price})

    def get_system_integration_status(self):
        return {"integrations": self.operations_hub.dashboard(self.business.id)["integrations"]}

    def create_business_alert(self, name, condition, channel, recipient):
        return self.operations_hub.create_alert(self.business.id, name, condition, channel, recipient)

    def get_operations_dashboard(self):
        return self.operations_hub.dashboard(self.business.id)

    def get_aura_capabilities(self, search=None, mode=None, status=None):
        return {
            "summary": capability_summary(),
            "capabilities": capability_catalog(
                search=search or None,
                mode=mode or None,
                status=status or None,
            ),
        }

    def get_connection_requirements(self, provider=None):
        registry = IntegrationRegistry()
        if provider:
            return {"connection": registry.status(provider), "external_connections_active": False}
        return registry.checklist()

    def get_business_command_center(self):
        return self.command_center.dashboard(self.business.id)

    def get_daily_executive_briefing(self):
        return self.command_center.executive_briefing(
            self.business.id,
            self.operations_hub.dashboard(self.business.id),
        )

    def create_business_goal(self, title, metric, target, current=0, due_date=None):
        return self.command_center.create_goal(
            self.business.id, title, metric, target, current, due_date
        )

    def create_business_task(self, title, owner, priority="medium", due_date=None):
        return self.command_center.create_task(
            self.business.id, title, owner, priority, due_date
        )

    def update_business_goal(self, goal_id, current):
        return self.command_center.update_goal_progress(
            self.business.id, goal_id, current, actor="aura_on_owner_instruction"
        )

    def complete_business_task(self, task_id):
        return self.command_center.complete_task(
            self.business.id, task_id, actor="aura_on_owner_instruction"
        )

    def reopen_business_task(self, task_id):
        return self.command_center.reopen_task(
            self.business.id, task_id, actor="aura_on_owner_instruction"
        )

    def add_business_knowledge(self, title, content, source="owner", source_uri=None):
        return self.command_center.add_knowledge(
            self.business.id, title, content, source, source_uri
        )

    def search_business_knowledge(self, query, limit=8):
        return self.command_center.search_knowledge(self.business.id, query, limit)

    def create_business_risk(self, title, likelihood, impact, mitigation, owner):
        return self.command_center.create_risk(
            self.business.id, title, likelihood, impact, mitigation, owner
        )

    def resolve_business_risk(self, risk_id, resolution):
        return self.command_center.resolve_risk(
            self.business.id, risk_id, resolution, actor="aura_on_owner_instruction"
        )

    def record_business_decision(self, decision, evidence, alternatives, owner, review_date=None):
        return self.command_center.record_decision(
            self.business.id, decision, evidence, alternatives, owner, review_date
        )

    def record_inventory_level(self, item, quantity, reorder_level, unit="units"):
        return self.command_center.record_inventory(
            self.business.id, item, quantity, reorder_level, unit
        )

    def adjust_business_inventory(self, inventory_id, quantity, reorder_level=None):
        return self.command_center.adjust_inventory(
            self.business.id, inventory_id, quantity, reorder_level,
            actor="aura_on_owner_instruction",
        )

    def add_business_supplier(self, name, item, contact, lead_time_days, risk_notes=""):
        return self.command_center.add_supplier(
            self.business.id, name, item, contact, lead_time_days, risk_notes
        )

    def create_customer_support_ticket(self, customer, issue, priority="medium", owner="Owner"):
        return self.command_center.create_support_ticket(
            self.business.id, customer, issue, priority, owner
        )

    def close_customer_support_ticket(self, ticket_id, resolution):
        return self.command_center.close_support_ticket(
            self.business.id, ticket_id, resolution,
            actor="aura_on_owner_instruction",
        )

    def record_business_expense(self, description, amount, currency, category, period):
        return self.command_center.record_expense(
            self.business.id, description, amount, currency, category, period
        )

    def create_growth_experiment(self, name, hypothesis, metric, budget, duration_days, stop_condition):
        return self.command_center.create_experiment(
            self.business.id, name, hypothesis, metric, budget, duration_days, stop_condition
        )

    def update_growth_experiment(self, experiment_id, status, result_note=""):
        return self.command_center.update_experiment_status(
            self.business.id, experiment_id, status, result_note,
            actor="aura_on_owner_instruction",
        )

    def calculate_cash_runway(self, cash_balance, monthly_revenue, monthly_expenses):
        return self.command_center.cash_runway(cash_balance, monthly_revenue, monthly_expenses)

    def calculate_customer_lifetime_value(
        self, average_order_value, purchases_per_year, years, gross_margin_percent=100
    ):
        return self.command_center.customer_lifetime_value(
            average_order_value, purchases_per_year, years, gross_margin_percent
        )

    def calculate_campaign_profitability(self, revenue, ad_spend, other_costs=0):
        return self.command_center.campaign_profitability(revenue, ad_spend, other_costs)

    def forecast_business_sales(self, history, periods=3):
        return self.command_center.forecast_sales(history, periods)

    def record_business_metrics(self, period, currency, revenue, expenses, customer_count, leads_generated, conversions):
        result = self.operations_hub.record_metrics(
            self.business.id, period, currency, revenue, expenses,
            customer_count, leads_generated, conversions,
        )
        self._sync_business_from_operations()
        return result

    def record_department_update(self, department, period, metrics, notes=""):
        return self.operations_hub.record_department_update(
            self.business.id,
            department,
            period,
            metrics,
            notes,
            source="owner_or_connected_system",
        )

    def get_growth_recommendations(self):
        return self.operations_hub.growth_recommendations(self.business.id)

    def evaluate_proactive_alerts(self):
        return self.operations_hub.evaluate_proactive_alerts(self.business.id)

    def analyse_offer_bundles(self, raw_data, format):
        return self.operations_hub.analyse_bundle_opportunities(
            self.business.id, raw_data, format
        )

    def analyse_innovation_opportunity(
        self,
        name,
        customer_problem,
        evidence,
        strategic_fit,
        feasibility,
        differentiation,
    ):
        return self.operations_hub.analyse_innovation_opportunity(
            self.business.id,
            name,
            customer_problem,
            evidence,
            strategic_fit,
            feasibility,
            differentiation,
        )

    def run_due_external_actions(self):
        return self.operations_hub.run_due_approved_actions(self.business.id)

    # =========================================================

    # GEMINI ADAPTER

    # =========================================================

    def names(self):

        names = [

            "store_business_memory",

            "delete_business_memory",

            "update_business_memory",

            "search_business_memory",

            "get_recent_business_memories",

            "get_business_overview",

            "get_business_health",

            "get_business_trends",

            "get_business_recommendations",

            "get_business_intelligence",

            "research_market_with_google",

            "list_business_automations",

            "propose_business_automation_change",

            "list_automation_change_requests",

            "route_incoming_lead", "schedule_customer_follow_up",
            "save_generated_content",
            "analyse_ad_creative", "generate_business_report",
            "extract_business_data", "start_customer_onboarding",
            "save_business_proposal", "get_system_integration_status",
            "create_business_alert", "get_operations_dashboard",
            "record_business_metrics",

            "get_aura_capabilities", "get_connection_requirements",
            "get_business_command_center", "get_daily_executive_briefing",
            "create_business_goal", "create_business_task",
            "update_business_goal", "complete_business_task", "reopen_business_task",
            "add_business_knowledge", "search_business_knowledge",
            "create_business_risk", "resolve_business_risk", "record_business_decision",
            "record_inventory_level", "adjust_business_inventory", "add_business_supplier",
            "create_customer_support_ticket", "close_customer_support_ticket", "record_business_expense",
            "create_growth_experiment", "update_growth_experiment", "calculate_cash_runway",
            "calculate_customer_lifetime_value", "calculate_campaign_profitability",
            "forecast_business_sales",

            "record_department_update", "get_growth_recommendations",
            "evaluate_proactive_alerts", "analyse_offer_bundles",
            "analyse_innovation_opportunity",

        ]

        if getattr(self.user_profile, "purpose", None) == "start_business":
            names.extend([
                "validate_startup_idea",
                "build_startup_offer",
                "calculate_startup_pricing",
                "build_startup_launch_plan",
                "get_startup_progress",
            ])

        return names

    def descriptions(self):

        return {

            "store_business_memory": (

                "Store a durable business fact, customer pattern, "

                "operational lesson, decision, or other information "

                "the user explicitly wants AURA to remember."

            ),

            "delete_business_memory": (

                "Delete a specific durable business memory when the "

                "user explicitly asks AURA to forget, remove, or erase it."

            ),

            "search_business_memory": (

                "Search AURA's durable business memory semantically "

                "for information relevant to the user's question."

            ),

            "get_recent_business_memories": (

                "Retrieve recently stored durable business memories."

            ),

            "get_business_overview": (

                "Get the current authoritative business "

                "profile and measurable business metrics."

            ),

            "get_business_health": (

                "Calculate the deterministic business "

                "health score, strengths, risks, and "

                "component scores."

            ),

            "get_business_trends": (

                "Get historical business metrics and "

                "revenue, expense, and customer growth rates."

            ),

            "get_business_recommendations": (

                "Get evidence-based business recommendations "

                "generated from deterministic business metrics."

            ),

            "get_business_intelligence": (

                "Get a complete business intelligence snapshot "

                "containing current metrics, health, trends, "

                "and evidence-based recommendations."

            ),

            "research_market_with_google": (
                "Research a current external market, competitor, pricing, customer, "
                "regulatory, or demand question using live Google Search grounding and "
                "return its sources. Use this before making current market claims."
            ),

            "validate_startup_idea": (
                "Validate a startup idea from user-provided evidence, create a "
                "customer interview guide, and save the result."
            ),
            "build_startup_offer": (
                "Build and save a clear startup offer from the customer, problem, "
                "solution, and outcome."
            ),
            "calculate_startup_pricing": (
                "Calculate and save contribution, gross margin, break-even sales, "
                "and expected monthly result from user-provided figures."
            ),
            "build_startup_launch_plan": (
                "Build and save a measurable weekly first-customer launch plan."
            ),
            "get_startup_progress": (
                "Retrieve the user's saved startup work and roadmap progress."
            ),
            "list_business_automations": "List saved business automations.",
            "propose_business_automation_change": (
                "Propose creating, updating, pausing, resuming, or deleting an "
                "automation. This never changes anything; the owner must approve it "
                "on the Automations page."
            ),
            "list_automation_change_requests": (
                "List pending owner-approval requests for automation changes."
            ),
            "route_incoming_lead": "Score, prioritise, and persist a lead from user-provided facts.",
            "schedule_customer_follow_up": "Draft and queue a WhatsApp or Gmail follow-up. This never sends without explicit approval.",
            "save_generated_content": "Save content AURA generated in chat as a draft asset.",
            "analyse_ad_creative": "Analyse user-provided ad metrics and recommend creative tests; it does not modify an ad platform.",
            "generate_business_report": "Save a report AURA composed from authoritative information.",
            "extract_business_data": "Extract rows and fields from CSV or JSON supplied by the user.",
            "start_customer_onboarding": "Create and persist a customer onboarding checklist.",
            "save_business_proposal": "Save a proposal AURA composed in chat as a draft.",
            "get_system_integration_status": "Check authoritative WhatsApp Business and Gmail connection status.",
            "create_business_alert": "Create a persistent alert rule; outbound delivery remains approval-gated.",
            "get_operations_dashboard": "Get leads, assets, customers, alerts, approvals, and integration status.",
            "record_business_metrics": "Persist user-provided reporting-period metrics for the real dashboard. Never invent values.",
            "record_department_update": "Record real user-supplied or connected-system numbers for finance, operations, marketing, sales, or customer success.",
            "get_growth_recommendations": "Get deterministic growth priorities based only on recorded operations and performance data.",
            "evaluate_proactive_alerts": "Evaluate verified business metrics and create deduplicated internal owner alerts for triggered conditions.",
            "analyse_offer_bundles": "Analyse order-level CSV or JSON with order_id and item fields to find products or services repeatedly bought together.",
            "analyse_innovation_opportunity": "Score an innovation opportunity from owner-provided evidence, strategic fit, feasibility, and differentiation.",
            "get_aura_capabilities": "Search the authoritative AURA capability catalogue and distinguish local, guided-foundation, and connection-required features.",
            "get_connection_requirements": "List inactive external connections and the credentials, permissions, and production controls required later. This never activates a provider.",
            "get_business_command_center": "Get goals, tasks, risks, inventory exceptions, support tickets, experiments, and audit activity from local records.",
            "get_daily_executive_briefing": "Generate a deterministic owner briefing from recorded AURA data, exceptions, and pending approvals.",
            "create_business_goal": "Create a measurable local goal with a metric, target, current value, and optional due date.",
            "create_business_task": "Create a prioritized local business task with an owner and optional due date.",
            "update_business_goal": "Update a goal's current verified value. Use only when the owner supplies or confirms the new value.",
            "complete_business_task": "Mark a local task complete only after the owner explicitly confirms it is complete.",
            "reopen_business_task": "Reopen a completed local task when the owner explicitly requests it.",
            "add_business_knowledge": "Save an owner-provided business knowledge entry with its source. Never label AURA inference as verified.",
            "search_business_knowledge": "Search the local business knowledge register for relevant owner-provided information.",
            "create_business_risk": "Record a business risk with transparent likelihood, impact, mitigation, and owner.",
            "resolve_business_risk": "Resolve a recorded risk with owner-confirmed resolution evidence.",
            "record_business_decision": "Record a decision, its evidence, considered alternatives, owner, and optional review date.",
            "record_inventory_level": "Record a verified inventory level and calculate whether it has reached its reorder point.",
            "adjust_business_inventory": "Update an existing inventory quantity and optional reorder level from owner-confirmed figures.",
            "add_business_supplier": "Add a local supplier record with item, contact, lead time, and risk notes.",
            "create_customer_support_ticket": "Create a local customer support ticket from facts supplied by the user.",
            "close_customer_support_ticket": "Close a recorded support ticket with owner-confirmed resolution evidence.",
            "record_business_expense": "Record a categorized owner-supplied expense without initiating a payment.",
            "create_growth_experiment": "Create a draft growth experiment with a hypothesis, metric, budget, duration, and stop condition.",
            "update_growth_experiment": "Update the state and result note of an existing growth experiment on the owner's instruction.",
            "calculate_cash_runway": "Calculate net burn and cash runway from supplied values without changing financial records.",
            "calculate_customer_lifetime_value": "Estimate revenue and contribution lifetime value from explicit assumptions.",
            "calculate_campaign_profitability": "Calculate campaign profit, return on cost, and return on ad spend from supplied values.",
            "forecast_business_sales": "Produce a transparent baseline sales forecast from at least two supplied historical values.",

        }

    def for_gemini(self):

        return {

            "store_business_memory":

                self.store_business_memory,

            "delete_business_memory":

                self.delete_business_memory,

            

            "update_business_memory": self.update_business_memory,
"search_business_memory":

                self.search_business_memory,

            "get_recent_business_memories":

                self.get_recent_business_memories,

            "get_business_overview":

                self.get_business_overview,

            "get_business_health":

                self.get_business_health,

            "get_business_trends":

                self.get_business_trends,

            "get_business_recommendations":

                self.get_business_recommendations,

            "get_business_intelligence":

                self.get_business_intelligence,

            "research_market_with_google": self.research_market_with_google,

            "validate_startup_idea": self.validate_startup_idea,

            "build_startup_offer": self.build_startup_offer,

            "calculate_startup_pricing": self.calculate_startup_pricing,

            "build_startup_launch_plan": self.build_startup_launch_plan,

            "get_startup_progress": self.get_startup_progress,

            "list_business_automations": self.list_business_automations,

            "propose_business_automation_change": self.propose_business_automation_change,

            "list_automation_change_requests": self.list_automation_change_requests,

            "route_incoming_lead": self.route_incoming_lead,
            "schedule_customer_follow_up": self.schedule_customer_follow_up,
            "save_generated_content": self.save_generated_content,
            "analyse_ad_creative": self.analyse_ad_creative,
            "generate_business_report": self.generate_business_report,
            "extract_business_data": self.extract_business_data,
            "start_customer_onboarding": self.start_customer_onboarding,
            "save_business_proposal": self.save_business_proposal,
            "get_system_integration_status": self.get_system_integration_status,
            "create_business_alert": self.create_business_alert,
            "get_operations_dashboard": self.get_operations_dashboard,
            "record_business_metrics": self.record_business_metrics,
            "record_department_update": self.record_department_update,
            "get_growth_recommendations": self.get_growth_recommendations,
            "evaluate_proactive_alerts": self.evaluate_proactive_alerts,
            "analyse_offer_bundles": self.analyse_offer_bundles,
            "analyse_innovation_opportunity": self.analyse_innovation_opportunity,
            "get_aura_capabilities": self.get_aura_capabilities,
            "get_connection_requirements": self.get_connection_requirements,
            "get_business_command_center": self.get_business_command_center,
            "get_daily_executive_briefing": self.get_daily_executive_briefing,
            "create_business_goal": self.create_business_goal,
            "create_business_task": self.create_business_task,
            "update_business_goal": self.update_business_goal,
            "complete_business_task": self.complete_business_task,
            "reopen_business_task": self.reopen_business_task,
            "add_business_knowledge": self.add_business_knowledge,
            "search_business_knowledge": self.search_business_knowledge,
            "create_business_risk": self.create_business_risk,
            "resolve_business_risk": self.resolve_business_risk,
            "record_business_decision": self.record_business_decision,
            "record_inventory_level": self.record_inventory_level,
            "adjust_business_inventory": self.adjust_business_inventory,
            "add_business_supplier": self.add_business_supplier,
            "create_customer_support_ticket": self.create_customer_support_ticket,
            "close_customer_support_ticket": self.close_customer_support_ticket,
            "record_business_expense": self.record_business_expense,
            "create_growth_experiment": self.create_growth_experiment,
            "update_growth_experiment": self.update_growth_experiment,
            "calculate_cash_runway": self.calculate_cash_runway,
            "calculate_customer_lifetime_value": self.calculate_customer_lifetime_value,
            "calculate_campaign_profitability": self.calculate_campaign_profitability,
            "forecast_business_sales": self.forecast_business_sales,

        }

    def schemas(self):
        rating = {"type": "integer", "minimum": 1, "maximum": 5}
        return {
            "research_market_with_google": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
            "validate_startup_idea": {
                "type": "object",
                "properties": {
                    "business_idea": {"type": "string"},
                    "target_customer": {"type": "string"},
                    "problem_clarity": rating,
                    "customer_clarity": rating,
                    "urgency": rating,
                    "willingness_to_pay": rating,
                    "customer_access": rating,
                },
                "required": [
                    "business_idea", "target_customer", "problem_clarity",
                    "customer_clarity", "urgency", "willingness_to_pay",
                    "customer_access",
                ],
            },
            "build_startup_offer": {
                "type": "object",
                "properties": {
                    key: {"type": "string"}
                    for key in ("target_customer", "problem", "solution", "outcome")
                },
                "required": ["target_customer", "problem", "solution", "outcome"],
            },
            "calculate_startup_pricing": {
                "type": "object",
                "properties": {
                    "currency": {"type": "string"},
                    "selling_price": {"type": "number", "exclusiveMinimum": 0},
                    "variable_cost": {"type": "number", "minimum": 0},
                    "monthly_fixed_cost": {"type": "number", "minimum": 0},
                    "expected_monthly_sales": {"type": "integer", "minimum": 0},
                },
                "required": ["currency", "selling_price", "variable_cost"],
            },
            "build_startup_launch_plan": {
                "type": "object",
                "properties": {
                    "goal": {"type": "string"},
                    "audience": {"type": "string"},
                    "channel": {"type": "string"},
                    "weekly_outreach": {"type": "integer", "minimum": 1},
                    "weeks": {"type": "integer", "minimum": 1, "maximum": 12},
                },
                "required": ["goal", "audience", "channel", "weekly_outreach", "weeks"],
            },
            "get_startup_progress": {"type": "object", "properties": {}},
            "propose_business_automation_change": {
                "type": "object",
                "properties": {
                    "change_type": {
                        "type": "string",
                        "enum": ["create", "update", "pause", "resume", "delete"],
                    },
                    "automation_id": {"type": "string"},
                    "reason": {"type": "string"},
                    "name": {"type": "string"},
                    "action_type": {
                        "type": "string",
                        "enum": [
                            "startup_progress_review", "business_health_review",
                            "memory_summary", "reminder",
                        ],
                    },
                    "instructions": {"type": "string"},
                    "frequency": {"type": "string", "enum": ["manual", "daily", "weekly"]},
                    "time_of_day": {"type": "string", "description": "24-hour UTC time in HH:MM format."},
                    "day_of_week": {"type": "string"},
                },
                "required": ["change_type", "reason"],
            },
            "list_business_automations": {"type": "object", "properties": {}},
            "list_automation_change_requests": {"type": "object", "properties": {}},
            "route_incoming_lead": {"type":"object","properties":{"name":{"type":"string"},"contact":{"type":"string"},"need":{"type":"string"},"urgency":rating,"budget_fit":rating,"source":{"type":"string"}},"required":["name","contact","need","urgency","budget_fit"]},
            "schedule_customer_follow_up": {"type":"object","properties":{"channel":{"type":"string","enum":["whatsapp","gmail"]},"recipient":{"type":"string"},"message":{"type":"string"},"subject":{"type":"string"},"scheduled_for":{"type":"string","description":"ISO 8601 UTC date-time"}},"required":["channel","recipient","message"]},
            "save_generated_content": {"type":"object","properties":{k:{"type":"string"} for k in ("content_type","title","audience","goal","content")},"required":["content_type","title","audience","goal","content"]},
            "analyse_ad_creative": {"type":"object","properties":{"impressions":{"type":"integer"},"clicks":{"type":"integer"},"spend":{"type":"number"},"conversions":{"type":"integer"}},"required":["impressions","clicks","spend","conversions"]},
            "generate_business_report": {"type":"object","properties":{k:{"type":"string"} for k in ("title","period","report_content")},"required":["title","period","report_content"]},
            "extract_business_data": {"type":"object","properties":{"raw_data":{"type":"string"},"format":{"type":"string","enum":["csv","json"]}},"required":["raw_data","format"]},
            "start_customer_onboarding": {"type":"object","properties":{k:{"type":"string"} for k in ("customer_name","contact","product","owner")},"required":["customer_name","contact","product","owner"]},
            "save_business_proposal": {"type":"object","properties":{k:{"type":"string"} for k in ("title","client_name","problem","solution","scope","price","proposal_content")},"required":["title","client_name","problem","solution","scope","price","proposal_content"]},
            "get_system_integration_status": {"type":"object","properties":{}},
            "create_business_alert": {"type":"object","properties":{k:{"type":"string"} for k in ("name","condition","channel","recipient")},"required":["name","condition","channel","recipient"]},
            "get_operations_dashboard": {"type":"object","properties":{}},
            "record_business_metrics": {"type":"object","properties":{"period":{"type":"string"},"currency":{"type":"string"},"revenue":{"type":"number","minimum":0},"expenses":{"type":"number","minimum":0},"customer_count":{"type":"integer","minimum":0},"leads_generated":{"type":"integer","minimum":0},"conversions":{"type":"integer","minimum":0}},"required":["period","currency","revenue","expenses","customer_count","leads_generated","conversions"]},
            "record_department_update": {
                "type": "object",
                "properties": {
                    "department": {"type": "string", "enum": ["finance", "operations", "marketing", "sales", "customer_success"]},
                    "period": {"type": "string"},
                    "metrics": {"type": "object", "additionalProperties": {"type": "number"}},
                    "notes": {"type": "string"},
                },
                "required": ["department", "period", "metrics"],
            },
            "get_growth_recommendations": {"type": "object", "properties": {}},
            "evaluate_proactive_alerts": {"type": "object", "properties": {}},
            "analyse_offer_bundles": {
                "type": "object",
                "properties": {"raw_data": {"type": "string"}, "format": {"type": "string", "enum": ["csv", "json"]}},
                "required": ["raw_data", "format"],
            },
            "analyse_innovation_opportunity": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "customer_problem": {"type": "string"},
                    "evidence": {"type": "string"},
                    "strategic_fit": rating,
                    "feasibility": rating,
                    "differentiation": rating,
                },
                "required": ["name", "customer_problem", "evidence", "strategic_fit", "feasibility", "differentiation"],
            },
            "get_aura_capabilities": {
                "type": "object", "properties": {
                    "search": {"type": "string"},
                    "mode": {"type": "string", "enum": ["Build", "Run", "Manage", "Grow"]},
                    "status": {"type": "string", "enum": ["local_ready", "foundation_ready", "connection_required"]},
                },
            },
            "get_connection_requirements": {"type": "object", "properties": {"provider": {"type": "string"}}},
            "get_business_command_center": {"type": "object", "properties": {}},
            "get_daily_executive_briefing": {"type": "object", "properties": {}},
            "create_business_goal": {
                "type": "object", "properties": {
                    "title": {"type": "string"}, "metric": {"type": "string"},
                    "target": {"type": "number"}, "current": {"type": "number"},
                    "due_date": {"type": "string"},
                }, "required": ["title", "metric", "target"],
            },
            "create_business_task": {
                "type": "object", "properties": {
                    "title": {"type": "string"}, "owner": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "due_date": {"type": "string"},
                }, "required": ["title", "owner"],
            },
            "update_business_goal": {
                "type": "object", "properties": {
                    "goal_id": {"type": "string"}, "current": {"type": "number"},
                }, "required": ["goal_id", "current"],
            },
            "complete_business_task": {
                "type": "object", "properties": {"task_id": {"type": "string"}},
                "required": ["task_id"],
            },
            "reopen_business_task": {
                "type": "object", "properties": {"task_id": {"type": "string"}},
                "required": ["task_id"],
            },
            "add_business_knowledge": {
                "type": "object", "properties": {
                    "title": {"type": "string"}, "content": {"type": "string"},
                    "source": {"type": "string"}, "source_uri": {"type": "string"},
                }, "required": ["title", "content"],
            },
            "search_business_knowledge": {
                "type": "object", "properties": {
                    "query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                }, "required": ["query"],
            },
            "create_business_risk": {
                "type": "object", "properties": {
                    "title": {"type": "string"}, "likelihood": rating, "impact": rating,
                    "mitigation": {"type": "string"}, "owner": {"type": "string"},
                }, "required": ["title", "likelihood", "impact", "mitigation", "owner"],
            },
            "resolve_business_risk": {
                "type": "object", "properties": {
                    "risk_id": {"type": "string"}, "resolution": {"type": "string"},
                }, "required": ["risk_id", "resolution"],
            },
            "record_business_decision": {
                "type": "object", "properties": {
                    "decision": {"type": "string"}, "evidence": {"type": "string"},
                    "alternatives": {"type": "array", "items": {"type": "string"}},
                    "owner": {"type": "string"}, "review_date": {"type": "string"},
                }, "required": ["decision", "evidence", "alternatives", "owner"],
            },
            "record_inventory_level": {
                "type": "object", "properties": {
                    "item": {"type": "string"}, "quantity": {"type": "number", "minimum": 0},
                    "reorder_level": {"type": "number", "minimum": 0}, "unit": {"type": "string"},
                }, "required": ["item", "quantity", "reorder_level"],
            },
            "adjust_business_inventory": {
                "type": "object", "properties": {
                    "inventory_id": {"type": "string"},
                    "quantity": {"type": "number", "minimum": 0},
                    "reorder_level": {"type": "number", "minimum": 0},
                }, "required": ["inventory_id", "quantity"],
            },
            "add_business_supplier": {
                "type": "object", "properties": {
                    "name": {"type": "string"}, "item": {"type": "string"},
                    "contact": {"type": "string"}, "lead_time_days": {"type": "integer", "minimum": 0},
                    "risk_notes": {"type": "string"},
                }, "required": ["name", "item", "contact", "lead_time_days"],
            },
            "create_customer_support_ticket": {
                "type": "object", "properties": {
                    "customer": {"type": "string"}, "issue": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "owner": {"type": "string"},
                }, "required": ["customer", "issue"],
            },
            "close_customer_support_ticket": {
                "type": "object", "properties": {
                    "ticket_id": {"type": "string"}, "resolution": {"type": "string"},
                }, "required": ["ticket_id", "resolution"],
            },
            "record_business_expense": {
                "type": "object", "properties": {
                    "description": {"type": "string"}, "amount": {"type": "number", "minimum": 0},
                    "currency": {"type": "string"}, "category": {"type": "string"},
                    "period": {"type": "string"},
                }, "required": ["description", "amount", "currency", "category", "period"],
            },
            "create_growth_experiment": {
                "type": "object", "properties": {
                    "name": {"type": "string"}, "hypothesis": {"type": "string"},
                    "metric": {"type": "string"}, "budget": {"type": "number", "minimum": 0},
                    "duration_days": {"type": "integer", "minimum": 1},
                    "stop_condition": {"type": "string"},
                }, "required": ["name", "hypothesis", "metric", "budget", "duration_days", "stop_condition"],
            },
            "update_growth_experiment": {
                "type": "object", "properties": {
                    "experiment_id": {"type": "string"},
                    "status": {"type": "string", "enum": ["draft", "running", "completed", "stopped"]},
                    "result_note": {"type": "string"},
                }, "required": ["experiment_id", "status"],
            },
            "calculate_cash_runway": {
                "type": "object", "properties": {
                    "cash_balance": {"type": "number", "minimum": 0},
                    "monthly_revenue": {"type": "number", "minimum": 0},
                    "monthly_expenses": {"type": "number", "minimum": 0},
                }, "required": ["cash_balance", "monthly_revenue", "monthly_expenses"],
            },
            "calculate_customer_lifetime_value": {
                "type": "object", "properties": {
                    "average_order_value": {"type": "number", "minimum": 0},
                    "purchases_per_year": {"type": "number", "minimum": 0},
                    "years": {"type": "number", "minimum": 0},
                    "gross_margin_percent": {"type": "number", "minimum": 0, "maximum": 100},
                }, "required": ["average_order_value", "purchases_per_year", "years"],
            },
            "calculate_campaign_profitability": {
                "type": "object", "properties": {
                    "revenue": {"type": "number", "minimum": 0},
                    "ad_spend": {"type": "number", "minimum": 0},
                    "other_costs": {"type": "number", "minimum": 0},
                }, "required": ["revenue", "ad_spend"],
            },
            "forecast_business_sales": {
                "type": "object", "properties": {
                    "history": {"type": "array", "items": {"type": "number", "minimum": 0}},
                    "periods": {"type": "integer", "minimum": 1, "maximum": 24},
                }, "required": ["history"],
            },
        }

    @staticmethod
    def _automation_id_schema():
        return {
            "type": "object",
            "properties": {"automation_id": {"type": "string"}},
            "required": ["automation_id"],
        }
