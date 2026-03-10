# MART — Enhancement Suggestions 🚀

## 🔴 High Impact — Core Functionality

1. **Async/Parallel Scraping** — URLs are scraped sequentially. Using `asyncio` + `aiohttp` would speed up scraping 5-10x since 10 URLs are hit per query.

2. **PDF & Document Support** — Currently only `<p>` tags are scraped. Add support for PDFs (via `PyPDF2`), academic papers, and other document types to broaden research quality.

3. **Caching Layer** — Same queries re-scrape and re-embed everything. Add a cache (Redis or SQLite) to store previously scraped content and embeddings, saving time and API costs.

4. **Better Chunking Strategy** — Semantic chunking (split by topic/section) instead of fixed character counts would improve retrieval accuracy significantly.

5. **Persistent Vector Store** — FAISS is in-memory and lost after each session. Persist to disk or use a managed DB like **Chroma** or **Pinecone** so users can build on past research.

---

## 🟡 Medium Impact — Quality & UX

6. **Streaming LLM Responses** — Use Groq's streaming API so the user sees the report being written in real time instead of waiting for the full response.

7. **Source Attribution** — Currently reference links are appended at the end. Map specific claims to their source URLs using chunk metadata, so users can verify individual facts.

8. **Multi-Query Decomposition** — For complex queries like *"Compare React vs Vue for enterprise apps"*, decompose into sub-queries, research each separately, then merge results.

9. **Conversation History** — Add session memory so users can ask follow-up questions like *"Go deeper on point 3"* or *"Now compare it with X"*.

10. **Export Options** — Let users download the report as PDF, DOCX, or share via a link.

---

## 🟢 Nice to Have — Polish & Robustness

11. **Error Handling & Retries** — Add retry logic with exponential backoff for API calls (Serper, Groq). A single API failure can currently crash the workflow.

12. **Rate Limiting** — Groq has rate limits on free tier. Add token tracking and graceful handling when limits are hit.

13. **Configurable Search Sources** — Let users choose sources (e.g., only academic papers via Google Scholar, or only news via Serper's news endpoint).

14. **Progress Bar** — Replace static chat bubbles with a Streamlit progress bar showing `Step 3/10: Scraping URLs...` for better UX.

15. **Unit Tests** — There are no tests currently. Add tests for each agent and tool, especially for the JSON parsing in the reviewer and the feedback loop logic.

16. **Dockerize** — Add a `Dockerfile` for easy deployment and reproducibility.

17. **Switch Embedding Model** — `all-MiniLM-L6-v2` is good but small. Consider upgrading to `all-mpnet-base-v2` or `BGE-small` for better retrieval accuracy with minimal speed trade-off.

---

## 🚀 Advanced / Differentiators

18. **Multi-Modal Research** — Analyze images, charts, and tables from web pages (using a vision model) in addition to text.

19. **Agent Memory & Learning** — Track which types of queries get high reviewer scores and use that to improve the query enhancer over time.

20. **Collaborative Mode** — Multiple users can research the same topic and the system merges/deduplicates findings.



Instead of dark web, add more surface-level OSINT sources that are equally impressive but safe:

Academic papers → Google Scholar API, Semantic Scholar API, arXiv
News → Serper's news endpoint, NewsAPI
Social media → Reddit API, Twitter/X API
Government data → public datasets, patent databases
Technical docs → Stack Overflow, GitHub