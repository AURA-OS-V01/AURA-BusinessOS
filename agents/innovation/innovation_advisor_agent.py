
class InnovationAdvisorAgent:

    def __init__(self, llm_client, memory_system):

        self.llm = llm_client

        self.memory = memory_system

        self.role = "Chief Strategy Officer"

    def generate_recommendations(

        self,

        business,

        evidence,

    ) -> str:

        historical_context = self.memory.retrieve(

            business.id,

            limit=5,

        )

        prompt = f"""

You are the Chief Strategy Officer for {business.name}.

BUSINESS:

Industry: {business.industry}

Location: {business.location}

Stage: {business.stage}

AUTHORITATIVE BUSINESS EVIDENCE:

{evidence}

HISTORICAL BUSINESS MEMORY:

{historical_context}

Your job is to identify strategic opportunities and risks

using the supplied evidence and historical context.

RULES:

- Deterministic business metrics are authoritative.

- Do not invent business performance numbers.

- Do not invent historical facts.

- Do not fabricate confidence percentages.

- Clearly distinguish measured evidence from strategic judgment.

- If evidence is insufficient, say what information is missing.

Provide:

1. Two highest-value strategic initiatives

2. Evidence supporting each initiative

3. Expected business objective

4. Main implementation risk

5. What should be measured to determine whether the initiative worked

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

