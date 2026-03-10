from backend.api.groq_api import GroqClient
from backend.config import Config
import json
from backend.utils import remove_code_markers

class ResearchPlannerAgent:
    def __init__(self):
        groq_instance = GroqClient()
        self.client = groq_instance.get_groq_client()

    def prompt_template(self, enhanced_query, selected_sources):
        # We only want the LLM to generate queries for the sources the user actually selected
        sources_str = ", ".join(selected_sources)
        
        prompt = f"""
You are a Research Planner Agent. Your job is to analyze a search query and create a strategic research plan.
Different research sources require different terminology to get the best results.

### Inputs
Original User Query: "{enhanced_query}"
Selected Sources: [{sources_str}]

### Your Task
1. **Relevance Check**: First, determine if the user's query is fundamentally compatible with the selected sources.
   - Example 1: Asking for "MacBook Pro reviews" when ONLY "gov" is selected is NOT relevant.
   - Example 2: Asking for "how to fix asyncio error" when ONLY "news" is selected is NOT relevant.
   - If it is NOT relevant, provide a brief, helpful `relevance_message` saying why, and suggest what related queries *would* work for those sources (e.g., "Government databases don't have consumer reviews. You might want to consider 'FCC regulations on laptops' instead. Or, explicitly tell them to select a different source").
2. **Complexity Analysis**: If relevant, analyze if the query is complex enough to require sub-topics, or simple enough to just search directly.
3. **Query Generation**: Generate optimized search queries FOR EACH of the selected sources:
   - "web": Optimize for Google (SEO-friendly, clear, concise).
   - "news": Optimize for news articles (trending keywords, recency, industry terms).
   - "academic": Optimize for academic papers (formal terminology, theories, architectures, taxonomy).
   - "gov": Optimize for government datasets and patents. **CRITICAL**: You MUST append appropriate domain restrictors based on the location mentioned in the query. (e.g. If India, append `(site:.gov.in OR site:.nic.in)`; if US, append `(site:.gov OR site:.mil)`; if UK, append `(site:.gov.uk)`). For patents, append `site:patents.google.com`.
   - "tech": Optimize for technical documentation. You MUST append domain restrictors for tech sites (e.g. `(site:stackoverflow.com OR site:github.com OR site:docs.microsoft.com)`).

### Output format
You MUST return ONLY a valid JSON object. Do not include any markdown formatting, explanations, or additional text outside the JSON.

{{
    "is_relevant": true/false,
    "relevance_message": "Explanation of why it's not relevant, and what they could search instead (leave empty if relevant)",
    "is_complex": true/false,
    "sub_topics": [
        "Sub-topic 1 (only if complex and relevant, otherwise empty list)",
        "Sub-topic 2"
    ],
    "source_queries": {{
        // ONLY include the sources listed in "Selected Sources" above (leave empty if not relevant)
        "web": "optimized query for web (if selected)",
        "news": "optimized query for news (if selected)",
        "academic": "optimized query for academic (if selected)",
        "gov": "optimized query for gov (if selected)",
        "tech": "optimized query for tech (if selected)"
    }}
}}
"""
        return prompt

    def get_research_plan(self, enhanced_query, selected_sources):
        """
        Calls the LLM to generate the research plan.
        Returns a dictionary with the structured plan, or a fallback plan if parsing fails.
        """
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": self.prompt_template(enhanced_query, selected_sources),
                    }
                ],
                model=Config.GROQ_MODEL_NAME,
                temperature=0.2, # Low temperature for more deterministic JSON output
            )

            response = chat_completion.choices[0].message.content
            cleaned_response = remove_code_markers(response)
            
            plan = json.loads(cleaned_response)
            return plan

        except Exception as e:
            print(f"\n⚠️ Planner Agent failed: {e}. Falling back to default plan.")
            # Fallback plan: just use the enhanced query for all selected sources
            fallback_queries = {source: enhanced_query for source in selected_sources}
            return {
                "is_relevant": True,
                "relevance_message": "",
                "is_complex": False,
                "sub_topics": [],
                "source_queries": fallback_queries
            }
