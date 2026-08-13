
class PersonalPerformanceAgent:

    def __init__(self, llm_client):

        self.llm = llm_client

        self.role = "Chief of Staff"

    def generate_daily_briefing(

        self,

        business,

        health_data,

        evidence=None,

    ) -> str:

        evidence = evidence or {}

        prompt = f"""

You are the Chief of Staff for {business.name}.

BUSINESS:

Industry: {business.industry}

Location: {business.location}

Stage: {business.stage}

AUTHORITATIVE BUSINESS EVIDENCE:

{evidence}

HEALTH ASSESSMENT:

{health_data}

Prepare a concise executive briefing covering:

1. Current business position

2. Most important strengths

3. Most important risks

4. Highest-priority actions

5. Decisions the owner should consider

6. Missing information that should be collected

RULES:

- Treat supplied deterministic metrics as authoritative.

- Do not invent business metrics.

- Clearly distinguish facts from recommendations.

- Do not fabricate confidence percentages.

- Do not present assumptions as measured results.

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

