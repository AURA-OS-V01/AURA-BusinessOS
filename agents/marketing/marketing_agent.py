
class MarketingAgent:

    def __init__(self, llm_client):

        self.llm = llm_client

        self.role = "Chief Marketing Officer"

    def generate_launch_strategy(

        self,

        business,

        research_summary: str,

        evidence=None,

    ) -> str:

        evidence = evidence or {}

        prompt = f"""

You are the Chief Marketing Officer for {business.name}.

BUSINESS:

Industry: {business.industry}

Location: {business.location}

Stage: {business.stage}

MEASURED BUSINESS EVIDENCE:

{evidence}

MARKET RESEARCH:

{research_summary}

RULES:

- Do not invent business performance numbers.

- Do not fabricate conversion rates.

- Do not fabricate expected campaign impact.

- Recommendations must be traceable to the supplied evidence

  or clearly labeled as strategic suggestions.

- If retention or customer growth is weak, address that explicitly.

- If customer growth is strong, explain how marketing can support

  sustainable growth.

Develop:

1. Brand positioning

2. Priority customer segments

3. Recommended acquisition channels

4. Retention strategy

5. 30-day marketing roadmap

6. Metrics the business should measure

7. Experiments that could validate the strategy

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

