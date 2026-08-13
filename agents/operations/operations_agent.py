
class OperationsAgent:

    def __init__(self, llm_client):

        self.llm = llm_client

        self.role = "Chief Operating Officer"

    def generate_operations_plan(

        self,

        business,

        evidence=None,

    ) -> str:

        evidence = evidence or {}

        prompt = f"""

You are the Chief Operating Officer for {business.name}.

BUSINESS:

Industry: {business.industry}

Location: {business.location}

Stage: {business.stage}

MEASURED BUSINESS EVIDENCE:

{evidence}

RULES:

- Do not invent operational performance data.

- Distinguish measured facts from recommendations.

- Prioritize operational changes that address identified risks.

- Do not assume the business has resources that were not provided.

Develop:

1. Critical operational priorities

2. Daily operating workflow

3. Supplier/resource requirements

4. Systems and tools that may help

5. Process improvements

6. Hiring considerations

7. Operational metrics to track

8. Risks that should be monitored

"""

        return self.llm.generate(

            prompt,

            role=self.role,

        )

