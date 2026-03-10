import requests
import json
import time
from json import JSONDecodeError
from backend.config import Config


class NewsCollector:
    """Collects news article links using Serper's /news endpoint."""

    def __init__(self, max_retries=3):
        self.max_retries = max_retries

    def get_news_links(self, query):
        """
        Fetch news article links from Serper's news endpoint.
        Uses the same API key as the web search — just a different URL.
        Includes retry logic with exponential backoff.
        """
        url = Config.SERPER_NEWS_URL

        payload = json.dumps({
            "q": query,
            "gl": Config.SERPER_COUNTRY,
            "num": Config.SERPER_NEWS_NUM_RESULTS
        })

        headers = {
            'X-API-KEY': Config.SERPER_API_KEY,
            'Content-Type': 'application/json'
        }

        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.post(url, headers=headers, data=payload, timeout=10)
                response.raise_for_status()

                results = response.json()
                news_links = [result["link"] for result in results.get("news", [])]

                print(f"\n📰 News: Found {len(news_links)} articles")
                return news_links

            except requests.exceptions.HTTPError as e:
                print(f"\n📰 News HTTP error (attempt {attempt}/{self.max_retries}): {e}")
            except requests.exceptions.RequestException as e:
                print(f"\n📰 News request error (attempt {attempt}/{self.max_retries}): {e}")
            except JSONDecodeError as e:
                print(f"\n📰 News JSON error (attempt {attempt}/{self.max_retries}): {e}")

            if attempt < self.max_retries:
                wait_time = 2 ** attempt  # Exponential backoff: 2s, 4s, 8s
                print(f"   Retrying in {wait_time}s...")
                time.sleep(wait_time)

        print("\n📰 News: All retries failed, returning empty list")
        return []
