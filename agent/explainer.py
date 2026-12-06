
import os
import time
from pathlib import Path

import ollama
from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load the project's .env file explicitly
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


class EvidenceExplainer:

    def __init__(self, model="llama3.2:3b", provider="gemini"):
        self.model = model
        self.provider = provider.lower()
        self.last_metrics = {}

        self.api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = "gemini-3.5-flash-lite"
        self.timeout = 180

    def _build_prompt(self, report):
        question = report["question"]
        evidence = report.get("evidence", [])

        if not evidence:
            return None

        context = ""

        for item in evidence:
            context += f"""
Function: {item.get('name', 'Unknown')}
File: {item.get('file', 'Unknown')}
Lines: {item.get('start_line', '?')}-{item.get('end_line', '?')}
Source code:

{item.get('code', '')}

--------------------------------
"""

        return f"""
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
5. Never invent functions or implementation details.
6. If evidence is insufficient, explicitly say so.
7. Distinguish actual implementation from assumptions.

Write a clear technical explanation.
"""

    def _generate_gemini(self, prompt):
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                timeout=self.timeout * 1000
            )
        )

        response = client.models.generate_content(
            model=self.gemini_model,
            contents=prompt
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        return response.text

    def _generate_ollama(self, prompt):
        client = ollama.Client(timeout=self.timeout)

        response = client.chat(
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
            options={"temperature": 0.1}
        )

        return response["message"]["content"]

    def generate(self, report):
        prompt = self._build_prompt(report)

        if prompt is None:
            return "No repository evidence was collected."

        # Try the preferred provider first
        if self.provider == "ollama":
            providers = ["ollama"]
        else:
            providers = ["gemini", "ollama"]

        errors = []
        total_start = time.perf_counter()

        for provider in providers:
            start = time.perf_counter()

            try:
                if provider == "gemini":
                    answer = self._generate_gemini(prompt)
                else:
                    answer = self._generate_ollama(prompt)

                elapsed = time.perf_counter() - start

                self.last_metrics = {
                    "provider": provider,
                    "response_time_seconds": round(elapsed, 3),
                    "fallback_used": provider != providers[0],
                    "total_time_seconds": round(
                        time.perf_counter() - total_start, 3
                    )
                }

                return answer

            except Exception as error:
                elapsed = time.perf_counter() - start

                errors.append(
                    f"{provider} failed after {elapsed:.3f}s: {error}"
                )

        self.last_metrics = {
            "provider": "none",
            "response_time_seconds": None,
            "fallback_used": len(providers) > 1,
            "total_time_seconds": round(
                time.perf_counter() - total_start, 3
            )
        }

        return (
            "LLM explanation could not be generated.\n\n"
            + "\n".join(errors)
            + "\n\nThe collected source-code evidence "
            "is still available in the investigation report."
        )

