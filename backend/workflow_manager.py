"""
1. Get user_query and selected sources from app.py
2. Get enhanced query using agent->query_enhancer.py
3. Pass enhanced query to agent->research_planner.py
4. Planner generates source-specific queries and sub-topics
5. Collect links from selected sources using specific queries
6. Pass the collected links to tools->webscraper.py
7. Pass the scraped data to tools->vector_store.py
8. Pass the vector data to tools->vector_retriever.py
9. Pass the retrieved context to tools->research.py
10. Loop up to three times using agents -> summarizer_agent.py and reviewer_agent.py
11. Add the reference links in the end of final answer
12. Return the final answer to app.py
"""
import streamlit as st
from backend.utils import styles
from backend.config import Config
from backend.agents.query_enhancer import QueryEnhancer
from backend.agents.research_planner import ResearchPlannerAgent
from backend.tools.links_collector import LinksCollector
from backend.tools.news_collector import NewsCollector
from backend.tools.academic_collector import AcademicCollector
from backend.tools.tech_collector import TechCollector
from backend.tools.gov_collector import GovCollector
from backend.tools.webscraper import WebScraper
from backend.tools.vector_store import VectorStore
from backend.tools.vector_retriever import VectorRetriever
from backend.tools.research import Research
from backend.agents.summarizer_agent import SummarizerAgent
from backend.agents.reviewer_agent import ReviewerAgent

# Source display labels and icons
SOURCE_INFO = {
    "web":      {"icon": "🌐", "label": "Web Search"},
    "news":     {"icon": "📰", "label": "News"},
    "academic": {"icon": "🎓", "label": "Academic Papers"},
    "gov":      {"icon": "🏛️", "label": "Government & Patents"},
    "tech":     {"icon": "💻", "label": "Technical Docs"},
}


class WorkflowManager:
    def __init__(self, user_query, sources=None):
        self.user_query = user_query
        self.sources = sources or ["web"]  # default to web only
        self.query_enhancer = QueryEnhancer()
        self.research_planner = ResearchPlannerAgent()
        self.links_collector = LinksCollector()
        self.news_collector = NewsCollector()
        self.academic_collector = AcademicCollector()
        self.gov_collector = GovCollector()
        self.tech_collector = TechCollector()
        self.web_scraper = WebScraper()
        self.vector_store = VectorStore()
        self.vector_retriever = VectorRetriever()
        self.summarizer_agent = SummarizerAgent()
        self.reviewer_agent = ReviewerAgent()

    def collect_all_links(self, source_queries):
        """
        Collect links from all selected sources using specialized queries for each.
        Tags them with source type, deduplicates, and caps at MAX_TOTAL_LINKS.
        Returns (all_links, source_tags) where source_tags maps url -> source name.
        """
        all_links = []
        source_tags = {}  # url -> source type for citation

        # Collect from each selected source
        if "web" in self.sources:
            web_query = source_queries.get("web", self.user_query) # Safe fallback
            web_links = self.links_collector.get_organic_links(query=web_query)
            for link in web_links:
                source_tags[link] = "web"
            all_links.extend(web_links)

            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">🌐</span>
                    <span class="url-role">Web Search: </span>
                    Found <span class="bold-text">{len(web_links)}</span> web results for '<span class="italic-text">{web_query}</span>'.
                </div>""", unsafe_allow_html=True)

        if "news" in self.sources:
            news_query = source_queries.get("news", self.user_query)
            news_links = self.news_collector.get_news_links(query=news_query)
            for link in news_links:
                source_tags[link] = "news"
            all_links.extend(news_links)

            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">📰</span>
                    <span class="url-role">News Search: </span>
                    Found <span class="bold-text">{len(news_links)}</span> news articles for '<span class="italic-text">{news_query}</span>'.
                </div>""", unsafe_allow_html=True)

        if "academic" in self.sources:
            academic_query = source_queries.get("academic", self.user_query)
            academic_links = self.academic_collector.get_academic_links(query=academic_query)
            for link in academic_links:
                source_tags[link] = "academic"
            all_links.extend(academic_links)

            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">🎓</span>
                    <span class="url-role">Academic Search: </span>
                    Found <span class="bold-text">{len(academic_links)}</span> academic papers for '<span class="italic-text">{academic_query}</span>'.
                </div>""", unsafe_allow_html=True)

        if "gov" in self.sources:
            gov_query = source_queries.get("gov", self.user_query)
            gov_links = self.gov_collector.get_gov_links(query=gov_query)
            for link in gov_links:
                source_tags[link] = "gov"
            all_links.extend(gov_links)

            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">🏛️</span>
                    <span class="url-role">Gov Search: </span>
                    Found <span class="bold-text">{len(gov_links)}</span> government/patent docs for '<span class="italic-text">{gov_query}</span>'.
                </div>""", unsafe_allow_html=True)

        if "tech" in self.sources:
            tech_query = source_queries.get("tech", self.user_query)
            tech_links = self.tech_collector.get_tech_links(query=tech_query)
            for link in tech_links:
                source_tags[link] = "tech"
            all_links.extend(tech_links)

            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">💻</span>
                    <span class="url-role">Tech Search: </span>
                    Found <span class="bold-text">{len(tech_links)}</span> technical docs for '<span class="italic-text">{tech_query}</span>'.
                </div>""", unsafe_allow_html=True)

        # Deduplicate while preserving order
        seen = set()
        unique_links = []
        for link in all_links:
            if link not in seen:
                seen.add(link)
                unique_links.append(link)

        # Cap total links to avoid overwhelming the pipeline
        max_links = Config.MAX_TOTAL_LINKS
        if len(unique_links) > max_links:
            print(f"\n⚠️ Capping links from {len(unique_links)} to {max_links}")
            unique_links = unique_links[:max_links]

        return unique_links, source_tags
        
    def _display_research_plan(self, plan):
        """Displays the generated research plan transparently to the user."""
        
        # Display sub-topics if it's a complex query
        if plan.get("is_complex", False) and plan.get("sub_topics"):
            sub_topics_html = "<ul>"
            for topic in plan["sub_topics"]:
                sub_topics_html += f"<li>{topic}</li>"
            sub_topics_html += "</ul>"
            
            st.markdown(f"""
                <div class="chat-box">
                    <span class="icon">🧠</span>
                    <span class="query-role">Planner Agent: </span>
                    Detected complex query. Breaking it down into sub-topics:
                    {sub_topics_html}
                </div>""", unsafe_allow_html=True)
                
        # Expandable box for source-specific queries to keep UI clean
        with st.expander("Show specific search queries generated by Planner"):
            for source, query in plan.get("source_queries", {}).items():
                if source in self.sources:
                    icon = SOURCE_INFO[source]["icon"]
                    label = SOURCE_INFO[source]["label"]
                    st.markdown(f"- {icon} **{label}:** `{query}`")

    def process_workflow(self):

        markdown_css = styles()

        # 1. Get enhanced query
        enhanced_query = self.query_enhancer.get_enhanced_query(user_query=self.user_query)

        print("\nENHANCED QUERY:", enhanced_query)
        st.markdown(f"""
            <div class="chat-box">
                <span class="icon">💡</span>
                <span class="query-role">Query Enhancer: </span>
                Original query enhanced to <span class="bold-text">{enhanced_query}</span>
            </div>""", unsafe_allow_html=True)

        # 2. Planning - Generate source-specific queries
        st.markdown(f"""
            <div class="chat-box">
                <span class="icon">🧠</span>
                <span class="query-role">Planner Agent: </span>
                Analyzing intent and planning research strategy...
            </div>""", unsafe_allow_html=True)
            
        research_plan = self.research_planner.get_research_plan(
            enhanced_query=enhanced_query,
            selected_sources=self.sources
        )
        
        # Check relevance before proceeding
        if not research_plan.get("is_relevant", True):
            st.warning(research_plan.get("relevance_message", "Query is not relevant to selected sources."))
            st.markdown(f"""
                <div class="chat-box" style="border-left: 4px solid #f39c12;">
                    <span class="icon">🛑</span>
                    <span class="query-role" style="color: #f39c12;">Relevance Check Failed: </span>
                    <br/>
                    The query you entered doesn't match the types of data found in the sources you selected. 
                    <br/><b>Pipeline halted to save your API resources.</b> Try adjusting your query or selecting different sources.
                </div>""", unsafe_allow_html=True)
            return "Research stopped because the query is not relevant to the selected sources. Please adjust your query or sources and try again.", 0

        self._display_research_plan(research_plan)

        # 3. Collect links from all selected sources using specialized queries
        sources_label = ", ".join(SOURCE_INFO[s]["label"] for s in self.sources)
        st.markdown(f"""
            <div class="chat-box">
                <span class="icon">🔍</span>
                <span class="url-role">Source Collector: </span>
                Executing search plan across: <span class="bold-text">{sources_label}</span>
            </div>""", unsafe_allow_html=True)

        all_links, source_tags = self.collect_all_links(source_queries=research_plan.get("source_queries", {}))

        print(f"\nTOTAL LINKS ({len(all_links)}):", all_links)
        st.markdown(f"""
            <div class="chat-box">
                <span class="icon">✅</span>
                <span class="url-role">Source Collector: </span>
                Collected <span class="bold-text">{len(all_links)}</span> unique URLs across all sources.
            </div>""", unsafe_allow_html=True)

        # 4. Get the Web Scraped Data
        scraped_data = self.web_scraper.scrape(urls=all_links)

        print("\nData Scraped Successfully..")
        st.markdown(f"""
            <div class="chat-box">
                <span class="icon">🕸️</span>
                <span class="scraper-role">Web Scraper: </span>
                Scraped content from collected URLs successfully.
            </div>""", unsafe_allow_html=True)

        # 5. Pass the scraped data to vector store
        vector_store = self.vector_store.store_data(data=scraped_data)

        print("\nStored the data in Vector Store..")

        # 6. Pass the vector data to vector retriever
        retrieved_data = self.vector_retriever.retrieve_similar_documents(query=self.user_query, vector_store=vector_store)

        print("\nRetrieved the similar documents..")

        # 7. Conduct research on the retrieved data
        # Note: We pass the complex sub_topics as additional context if they exist
        planning_context = ""
        if research_plan.get("is_complex") and research_plan.get("sub_topics"):
            planning_context = "\n[Planner Sub-topics: " + ", ".join(research_plan["sub_topics"]) + "]\n"
            
        self.research_agents = Research(
            query=enhanced_query + planning_context, # Add planning context to guide the summarizer
            context_data=retrieved_data,
            summarizer_agent=self.summarizer_agent,
            reviewer_agent=self.reviewer_agent,
            reference_links=all_links
        )

        research_response = self.research_agents.conduct_research()

        print("\nResearch Completed...")

        # 8. Extract and return results
        final_output = research_response["final_output"]
        iterations = research_response["iterations"]

        return final_output, iterations
