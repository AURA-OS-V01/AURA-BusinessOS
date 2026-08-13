
from typing import Any, Dict

from core.business.business_entity import BusinessEntity

from core.business.business_health import BusinessHealthEngine

from core.business.business_reporting import BusinessReportingService

from core.business.recommendations.business_recommendation_engine import (

    BusinessRecommendationEngine,

)

from core.memory.business_memory import BusinessMemory

from agents.executive.personal_performance_agent import (

    PersonalPerformanceAgent,

)

from agents.research.market_research_agent import MarketResearchAgent

from agents.marketing.marketing_agent import MarketingAgent

from agents.finance.finance_agent import FinanceAgent

from agents.operations.operations_agent import OperationsAgent

from agents.innovation.innovation_advisor_agent import (

    InnovationAdvisorAgent,

)

class BusinessOrchestrator:

    """

    Master coordination layer for AURA Business OS.

    Flow:

        Business Data

             ↓

        Reporting Service

             ↓

        Health + Recommendations

             ↓

        Shared Evidence

             ↓

        Department Agents

             ↓

        Unified Business Report

    """

    def __init__(

        self,

        business: BusinessEntity,

        llm_client,

    ):

        self.business = business

        self.reporting_service = BusinessReportingService()

        self.health_engine = BusinessHealthEngine()

        self.recommendation_engine = BusinessRecommendationEngine()

        self.memory = BusinessMemory()

        self.exec_agent = PersonalPerformanceAgent(llm_client)

        self.research_agent = MarketResearchAgent(llm_client)

        self.marketing_agent = MarketingAgent(llm_client)

        self.finance_agent = FinanceAgent(llm_client)

        self.operations_agent = OperationsAgent(llm_client)

        self.innovation_agent = InnovationAdvisorAgent(

            llm_client,

            self.memory,

        )

    def submit_reporting_period(

        self,

        data: Dict[str, Any],

    ) -> Dict[str, Any]:

        return self.reporting_service.submit_period(

            self.business,

            data,

        )

    def build_business_evidence(self) -> Dict[str, Any]:

        health_data = (

            self.health_engine.calculate_health_score(

                self.business.metrics,

                business=self.business,

            )

        )

        recommendations = (

            self.recommendation_engine.generate(

                self.business,

                health_data,

            )

        )

        latest = self.business.latest_snapshot()

        previous = self.business.previous_snapshot()

        return {

            "business": {

                "id": self.business.id,

                "name": self.business.name,

                "industry": self.business.industry,

                "location": self.business.location,

                "stage": self.business.stage,

                "goals": list(self.business.goals),

            },

            "current_metrics": (

                self.business.metrics.model_dump()

            ),

            "derived_metrics": {

                "net_profit": self.business.metrics.net_profit,

                "profit_margin": self.business.metrics.profit_margin,

                "revenue_growth_rate": (

                    self.business.revenue_growth_rate()

                ),

                "expense_growth_rate": (

                    self.business.expense_growth_rate()

                ),

                "customer_growth_rate": (

                    self.business.customer_growth_rate()

                ),

            },

            "health": health_data,

            "recommendations": recommendations,

            "history": {

                "has_previous_period": previous is not None,

                "latest_snapshot": (

                    latest.model_dump()

                    if latest

                    else None

                ),

                "previous_snapshot": (

                    previous.model_dump()

                    if previous

                    else None

                ),

            },

        }

    def run_master_cycle(self) -> Dict[str, Any]:

        print(

            f"\n[ORCHESTRATOR] Initiating master cycle "

            f"for: {self.business.name}..."

        )

        evidence = self.build_business_evidence()

        briefing = (

            self.exec_agent.generate_daily_briefing(

                self.business,

                evidence["health"],

                evidence=evidence,

            )

        )

        research_out = (

            self.research_agent.analyze_market(

                self.business,

                evidence=evidence,

            )

        )

        marketing_out = (

            self.marketing_agent.generate_launch_strategy(

                self.business,

                research_summary=research_out,

                evidence=evidence,

            )

        )

        finance_out = (

            self.finance_agent.generate_financial_model(

                self.business,

                marketing_strategy=marketing_out,

                evidence=evidence,

            )

        )

        operations_out = (

            self.operations_agent.generate_operations_plan(

                self.business,

                evidence=evidence,

            )

        )

        advisor_out = (

            self.innovation_agent.generate_recommendations(

                self.business,

                evidence,

            )

        )

        department_outputs = {

            "executive": briefing,

            "research": research_out,

            "marketing": marketing_out,

            "finance": finance_out,

            "operations": operations_out,

            "advisor": advisor_out,

        }

        unified_report = (

            self.reporting_service.build_full_report(

                business=self.business,

                health_data=evidence["health"],

                recommendations=evidence["recommendations"],

                department_outputs=department_outputs,

            )

        )

        return {

            "business_id": self.business.id,

            "business_name": self.business.name,

            "evidence": evidence,

            "health": evidence["health"],

            "recommendations": (

                evidence["recommendations"]

            ),

            "briefing": briefing,

            "research": research_out,

            "marketing": marketing_out,

            "finance": finance_out,

            "operations": operations_out,

            "advisor": advisor_out,

            "report": unified_report,

        }

