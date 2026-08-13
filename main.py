from core.business.business_entity import BusinessEntity
from core.business.business_orchestrator import BusinessOrchestrator

class MockLLM:
    def generate(self, prompt, role):
        return f"\n--- [{role.upper()} SYNCHRONIZED REPORT] ---\nProcessed via Master Orchestrator.\nSnippet: {prompt[:90].strip()}...\n"

def main():
    print("==========================================")
    print("   AURA BUSINESS OS - MASTER ORCHESTRATOR ")
    print("==========================================")
    
    # Initialize Business Entity with real baseline metrics
    my_business = BusinessEntity(
        id="b_carwash_01",
        name="Harare Mobile Car Wash",
        industry="Automotive Services",
        location="Harare",
        stage="startup",
        memory_id="mem_carwash_01"
    )

    my_business.update_metrics_from_source({
        "revenue": 1200.00,
        "expenses": 400.00,
        "cash_runway_months": 5.0,
        "retention_rate": 0.45
    })

    # Instantiate Orchestrator with mock intelligence layer
    llm = MockLLM()
    orchestrator = BusinessOrchestrator(my_business, llm)

    # Run complete automated loop
    results = orchestrator.run_master_cycle()

    print(f"\n[RESULT SUMMARY]")
    print(f"Business: {my_business.name}")
    print(f"Final Health Score: {results['health_score']}/100 ({results['status']})")
    print(results['briefing'])
    print(results['recommendations'])

    print("==========================================")
    print("    MASTER ORCHESTRATION CYCLE COMPLETE   ")
    print("==========================================")

if __name__ == "__main__":
    main()
