import requests
import time
import urllib.parse
from bs4 import BeautifulSoup
from backend.config import Config


class AcademicCollector:
    """Collects academic paper links from Semantic Scholar and arXiv APIs."""

    def __init__(self, max_retries=3):
        self.max_retries = max_retries

    def _request_with_retry(self, method, url, max_retries=None, **kwargs):
        """Generic HTTP request with exponential backoff retry logic."""
        retries = max_retries or self.max_retries
        kwargs.setdefault("timeout", 15)

        for attempt in range(1, retries + 1):
            try:
                response = requests.request(method, url, **kwargs)
                response.raise_for_status()
                return response
            except requests.exceptions.HTTPError as e:
                # Semantic Scholar returns 429 when rate limited
                if response.status_code == 429:
                    wait_time = min(2 ** attempt, 30)
                    print(f"\n🎓 Rate limited (attempt {attempt}/{retries}). Waiting {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print(f"\n🎓 HTTP error (attempt {attempt}/{retries}): {e}")
            except requests.exceptions.RequestException as e:
                print(f"\n🎓 Request error (attempt {attempt}/{retries}): {e}")

            if attempt < retries:
                time.sleep(2 ** attempt)

        return None

    def get_semantic_scholar_links(self, query):
        """
        Fetch paper links from Semantic Scholar API.
        Free API — no key required. Rate limit: 100 requests / 5 minutes.
        """
        url = Config.SEMANTIC_SCHOLAR_URL
        params = {
            "query": query,
            "limit": Config.ACADEMIC_NUM_RESULTS,
            "fields": "title,url,abstract,year,externalIds"
        }

        response = self._request_with_retry("GET", url, params=params)

        if not response:
            print("\n🎓 Semantic Scholar: All retries failed")
            return []

        try:
            data = response.json()
            papers = data.get("data", [])

            links = []
            for paper in papers:
                # Prefer the direct URL, fall back to DOI link
                if paper.get("url"):
                    links.append(paper["url"])
                elif paper.get("externalIds", {}).get("DOI"):
                    doi = paper["externalIds"]["DOI"]
                    links.append(f"https://doi.org/{doi}")

            print(f"\n🎓 Semantic Scholar: Found {len(links)} papers")
            return links

        except Exception as e:
            print(f"\n🎓 Semantic Scholar parsing error: {e}")
            return []

    def get_arxiv_links(self, query):
        """
        Fetch paper links from arXiv API.
        Free API — no key required. Returns XML/Atom feed.
        """
        encoded_query = urllib.parse.quote(query)
        url = f"{Config.ARXIV_API_URL}?search_query=all:{encoded_query}&max_results={Config.ARXIV_MAX_RESULTS}&sortBy=relevance"

        response = self._request_with_retry("GET", url)

        if not response:
            print("\n🎓 arXiv: All retries failed")
            return []

        try:
            soup = BeautifulSoup(response.text, "xml")
            entries = soup.find_all("entry")

            links = []
            for entry in entries:
                # Get the abstract page link (not the PDF directly)
                link_tag = entry.find("id")
                if link_tag:
                    links.append(link_tag.text.strip())

            print(f"\n🎓 arXiv: Found {len(links)} papers")
            return links

        except Exception as e:
            print(f"\n🎓 arXiv parsing error: {e}")
            return []

    def get_academic_links(self, query):
        """
        Fetch from both Semantic Scholar and arXiv, merge results.
        Deduplicates and returns combined list.
        """
        scholar_links = self.get_semantic_scholar_links(query)
        arxiv_links = self.get_arxiv_links(query)

        # Merge with deduplication
        seen = set()
        combined = []
        for link in scholar_links + arxiv_links:
            if link not in seen:
                seen.add(link)
                combined.append(link)

        print(f"\n🎓 Academic total: {len(combined)} unique papers")
        return combined
