import requests
import json
import time
from json import JSONDecodeError
from backend.config import Config

class GovCollector:
    """Collects links from public government datasets and patent databases using Serper."""

    def __init__(self, max_retries=3):
        self.max_retries = max_retries

    def get_gov_links(self, query):
        """
        Fetch links from government and patent domains.
        The specific domain operators are now generated dynamically by the Research Planner Agent 
        to ensure localization (e.g. using .gov.in for India).
        """
        url = Config.SERPER_URL

        payload = json.dumps({
            "q": query,
            "gl": Config.SERPER_COUNTRY,
            "num": Config.SERPER_GOV_NUM_RESULTS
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
                gov_links = [result["link"] for result in results.get("organic", [])]

                print(f"\n🏛️ Gov/Patents: Found {len(gov_links)} documents for query: '{restricted_query}'")
                return gov_links

            except requests.exceptions.HTTPError as e:
                print(f"\n🏛️ Gov HTTP error (attempt {attempt}/{self.max_retries}): {e}")
            except requests.exceptions.RequestException as e:
                print(f"\n🏛️ Gov request error (attempt {attempt}/{self.max_retries}): {e}")
            except JSONDecodeError as e:
                print(f"\n🏛️ Gov JSON error (attempt {attempt}/{self.max_retries}): {e}")

            if attempt < self.max_retries:
                wait_time = 2 ** attempt
                print(f"   Retrying in {wait_time}s...")
                time.sleep(wait_time)

        print("\n🏛️ Gov: All retries failed, returning empty list")
        return []
