from backend.api.groq_api import GroqClient
from backend.config import Config

class ReviewerAgent:
    def __init__(self):
        groq_instance = GroqClient()
        self.query_enhancer = groq_instance.get_groq_client()
    
    def prompt_template(self, query, context, research_output):
        prompt = f"""
You are a ruthless and meticulous Senior Research Editor. Your job is to evaluate an AI-generated research report.
You must hold the report to the highest standard of quality. Do NOT easily accept mediocre work.

### Inputs:
1. **Original User Query**: {query}
2. **Provided Context** (Fact-check against this): {context}
3. **Current Research Output**: {research_output}

### Formatting Constraints:
- Output MUST be **STRICTLY VALID JSON**. No markdown blocks around it, no introduction, no conclusion.

### Grading Criteria (Be Harsh!):
1. **Direct Answer (0-25)**: Did it actually answer the specific user query, or did it just ramble about related topics?
2. **Context Accuracy (0-25)**: Are there hallucinations? Did it ignore important facts provided in the Context?
3. **Depth & Citations (0-25)**: Is the analysis deep? Are there specific examples? Does it seamlessly integrate citations/sources if available?
4. **Professional Formatting (0-25)**: Does it use excellent Markdown? (Headers, bold text for emphasis, bullet points, readability).

### Scoring Logic:
- **85-100**: ACCEPTED (Excellent, only minor polish needed).
- **Below 85**: NOT ACCEPTED (Send it back for rewriting).

### Feedback Rules:
- Do NOT give generic feedback like "improve depth".
- BE SPECIFIC. Example: "You forgot to mention the 2026 tax brackets from the context." or "Your formatting is a wall of text, use bullet points."
- If the output is too short, demand more detail.

### Output JSON Format:
{{
    "status": "ACCEPTED" or "NOT ACCEPTED",
    "feedback": "<Specific, actionable instructions for the writer to fix the report>",
    "ACCEPTANCE_SCORE": <Total score out of 100>
}}
"""
        return prompt

    
    def get_review(self, user_query, context, research_output):
        chat_completion = self.query_enhancer.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": self.prompt_template(user_query, context, research_output),
                }
            ],
            model=Config.GROQ_MODEL_NAME,
            temperature=0.2,  # Low temp for harsh, consistent grading
            max_tokens=Config.GROQ_MAX_TOKENS,
        )

        response = chat_completion.choices[0].message.content

        return response