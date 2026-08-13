
class FinanceAgent:

    def __init__(self, llm_client):

        self.llm = llm_client

        self.role = "Chief Financial Officer"

    def generate_financial_model(

        self,

        business,

        marketing_strategy: str,

        evidence=None,

    ) -> str:

        evidence = evidence or {}

        prompt = f"""

You are the Chief Financial Officer for {business.name}.

BUSINESS:

Industry: {business.industry}

Stage: {business.stage}

MEASURED BUSINESS EVIDENCE:

{evidence}

MARKETING STRATEGY:

{marketing_strategy}

RULES:

- Use supplied measured numbers where available.

- Never invent current financial data.

- Clearly label assumptions.

- Do not fabricate confidence percentages.

- Do not present hypothetical projections as actual results.

- Show the formulas or reasoning behind calculations when possible.

- Identify missing financial data.

Provide:

1. Current financial interpretation

2. Revenue and expense trend

3. Margin considerations

4. Cash runway considerations

5. Break-even information where the available data supports it

6. Financial risks

7. Financial data that should be collected next

8. Financial questions the owner should answer before major spending

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

