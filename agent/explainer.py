
import ollama


class EvidenceExplainer:

    def __init__(self, model="llama3.2:3b"):
        self.model = model

    def generate(self, report):

        question = report["question"]
        evidence = report.get("evidence", [])

        if not evidence:
            return "No repository evidence was collected."

        # Build evidence context from actual source code
        context = ""

        for item in evidence:

            context += f"""
Function: {item['name']}
File: {item['file']}
Lines: {item['start_line']}-{item['end_line']}

Source code:
{item['code']}

--------------------------------
"""

        prompt = f"""
You are a software repository investigation assistant.

Answer the user's question using ONLY the repository
evidence supplied below.

USER QUESTION:
{question}

REPOSITORY EVIDENCE:
{context}

INSTRUCTIONS:

1. Explain the relevant execution flow.
2. Describe the responsibility of each relevant function.
3. Mention function calls and their relationships.
4. Cite file names and line numbers.
5. Do not invent functions, behavior, or implementation details.
6. If the evidence is insufficient, explicitly say so.
7. Distinguish what the code actually implements from
   what cannot be established from the available evidence.

Write a clear technical explanation.
"""

        try:

            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a careful code analyst. "
                            "Never fabricate source-code evidence."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.1
                }
            )

            return response["message"]["content"]

        except Exception as error:

            return (
                "LLM explanation could not be generated.\n"
                f"Reason: {error}\n\n"
                "The collected source-code evidence is still "
                "available in the investigation report."
            )
