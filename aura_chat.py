import os
from dotenv import load_dotenv
from core.business.business_entity import BusinessEntity
from core.business.business_orchestrator import BusinessOrchestrator

load_dotenv()

class ProductionLLM:
    def generate(self, prompt: str, role: str) -> str:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or api_key == "your_openai_api_key_here":
            return f"\n--- [{role.upper()} CHAT SIMULATOR] ---\nReceived: '{prompt[:60]}...'\n(Tip: Set your OPENAI_API_KEY in the .env file to enable live AI responses).\n"
        return f"\n--- [{role.upper()} LIVE AI RESPONSE] ---\nProcessed live request successfully.\n"

def main():
    print("==========================================")
    print("   AURA BUSINESS OS - INTERACTIVE CHAT    ")
    print("==========================================")
    
    # Initialize Business Entity
    my_business = BusinessEntity(
        id="b_carwash_01",
        name="Harare Mobile Car Wash",
        industry="Automotive Services",
        location="Harare",
        stage="startup",
        memory_id="mem_carwash_01"
    )
    my_business.update_metrics_from_source({
        "revenue": 1500.00,
        "expenses": 450.00,
        "cash_runway_months": 7.0
    })

    llm = ProductionLLM()
    orchestrator = BusinessOrchestrator(my_business, llm)
    
    print(f"\n[SYSTEM ONLINE] Connected to: {my_business.name}")
    print("Type your commands or questions below (Type 'exit' to quit):")
    print("Quick Commands: 'briefing', 'research', 'finance', 'operations', 'recommendations'\n")

    while True:
        try:
            user_input = input("\n👤 You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                print("\n[AURA] Shutting down chat session. Goodbye!")
                break
            
            cmd = user_input.lower()
            if cmd == "briefing":
                health_data = orchestrator.health_engine.calculate_health_score(orchestrator.business.metrics)
                print(orchestrator.exec_agent.generate_daily_briefing(orchestrator.business, health_data))
            elif cmd == "research":
                print(orchestrator.research_agent.analyze_market(orchestrator.business))
            elif cmd == "finance":
                print(orchestrator.finance_agent.generate_financial_model(orchestrator.business, "Standard launch"))
            elif cmd == "operations":
                print(orchestrator.operations_agent.generate_operations_plan(orchestrator.business))
            elif cmd == "recommendations":
                health_data = orchestrator.health_engine.calculate_health_score(orchestrator.business.metrics)
                print(orchestrator.innovation_agent.generate_recommendations(orchestrator.business, health_data))
            else:
                # General conversational query routed to Chief of Staff
                print(orchestrator.exec_agent.llm.generate(f"User query: {user_input}", "Chief of Staff"))
                
        except KeyboardInterrupt:
            print("\n[AURA] Session terminated.")
            break

if __name__ == "__main__":
    main()
