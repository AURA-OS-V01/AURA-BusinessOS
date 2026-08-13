
class MarketResearchAgent:

    def __init__(self, llm_client):

        self.llm = llm_client

        self.role = "Head of Market Research"

    def analyze_market(

        self,

        business,

        evidence=None,

    ) -> str:

        evidence = evidence or {}

        prompt = f"""

You are the Head of Market Research for {business.name}.

Your job is to research the market and identify opportunities

and risks relevant to this specific business.

BUSINESS:

Name: {business.name}

Industry: {business.industry}

Location: {business.location}

Stage: {business.stage}

MEASURED BUSINESS EVIDENCE:

{evidence}

IMPORTANT:

- Do not invent business metrics.

- Do not invent revenue, customer, retention, or financial data.

- Clearly distinguish external market assumptions from measured

  business data.

- If information is missing, say what needs to be researched.

Provide:

1. Target customer segments

2. Competitor categories

3. Market opportunities

4. Market risks

5. Research questions that should be answered next

6. How the market findings relate to the measured business data

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

