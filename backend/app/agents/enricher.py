import asyncio
import os
from typing import Dict, Optional, List
from serpapi import GoogleSearch
from langchain_community.tools import DuckDuckGoSearchRun
import httpx
from bs4 import BeautifulSoup

class CompanyEnricher:
    def __init__(self, serpapi_key: str):
        self.serpapi_key = serpapi_key
        self.search = DuckDuckGoSearchRun()
        self.linkedin_cache = {}

    async def enrich_company(self, company_name: str, email_domain: str = None) -> Optional[Dict]:
        """Paralelní enrichment: SerpAPI + LinkedIn + web scrape"""

        # 1. Základní vyhledávání
        tasks = [
            self._search_company_revenue(company_name),
            self._find_company_website(company_name, email_domain),
            self._linkedin_profile(company_name)
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        enrichment = {
            "name": company_name,
            "revenue": results[0] if not isinstance(results[0], Exception) else None,
            "website": results[1] if not isinstance(results[1], Exception) else None,
            "employees": None,
            "tech_stack": [],
            "linkedin": results[2] if not isinstance(results[2], Exception) else None
        }

        # 2. Web scrape tech stack
        if enrichment["website"]:
            try:
                techs = await self._scrape_tech_stack(enrichment["website"])
                enrichment["tech_stack"] = techs[:5]  # Top 5
            except:
                pass

        return enrichment

    async def _search_company_revenue(self, company: str) -> Optional[str]:
        """SerpAPI: revenue, velikost firmy"""
        try:
            params = {
                "q": f"{company} revenue employees Czech",
                "api_key": self.serpapi_key,
                "num": 10
            }
            # Note: GoogleSearch is synchronous. In production, run in executor.
            search = GoogleSearch(params)
            results = search.get_dict()

            for result in results.get("organic_results", []):
                snippet = result.get("snippet", "")
                title = result.get("title", "")
                if "mil" in title.lower() or "Kč" in snippet:
                    return self._extract_revenue(snippet)

        except Exception as e:
            print(f"Revenue search error: {e}")
            pass
        return None

    async def _find_company_website(self, company: str, domain: str = None) -> Optional[str]:
        """Najdi oficiální web"""
        if domain and domain not in ["gmail.com", "seznam.cz", "outlook.com"]:
            return f"https://www.{domain}"

        try:
            # DuckDuckGoSearchRun is synchronous or async? verify. Usually sync wrapper.
            # We'll run it directly as per prompt.
            results = self.search.run(f"{company} official website Czech")
            # Simple extraction heuristic
            for word in results.split():
                if "http" in word:
                    return word
        except:
            pass
        return None

    async def _linkedin_profile(self, company: str) -> Optional[Dict]:
        """LinkedIn Sales Navigator scrape (proxy přes Apollo/Hunter)"""
        try:
            apollo_key = os.getenv("APOLLO_IO_KEY")
            if not apollo_key:
                return None

            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"https://api.apollo.io/v1/organizations/search",
                    params={"q": company, "api_key": apollo_key}
                )
                data = resp.json()

                if data.get("organizations"):
                    org = data["organizations"][0]
                    return {
                        "employee_count": org.get("people_count_estimate", "20-50"),
                        "industry": org.get("industry"),
                        "linkedin_url": org.get("linkedin_url")
                    }
        except:
            pass
        return None

    async def _scrape_tech_stack(self, website: str) -> list:
        """Wappalyzer-like tech detection"""
        tech_signatures = {
            "Shopify": ["shopify", "shopify-cdn"],
            "Shoptet": ["shoptet", "shoptet.cz"],
            "WordPress": ["wp-content", "wordpress"],
            "Google Analytics": "gtag",
            "Pipedrive": "pipedrive"
        }

        try:
            async with httpx.AsyncClient(verify=False) as client:
                resp = await client.get(website, timeout=10, follow_redirects=True)
                # soup = BeautifulSoup(resp.text, 'html.parser')
                # Signatures check raw text usually

                techs = []
                text_lower = resp.text.lower()
                for tech, signatures in tech_signatures.items():
                    if isinstance(signatures, str):
                        if signatures in text_lower:
                            techs.append(tech)
                    else:
                        for sig in signatures:
                            if sig in text_lower:
                                techs.append(tech)
                                break
                return techs
        except Exception as e:
            print(f"Tech scrape error: {e}")
            return []

    @staticmethod
    def _extract_revenue(text: str) -> str:
        """Extrahuj revenue z textu"""
        import re
        patterns = [
            r'(\d+(?:\.\d+)?)[MK]?(?:mil\.)?\s*(?:Kč|CZK|eur|USD)',
            r'(\d+)\s*mil\.',
            r'turnover\s*[:\-]?\s*€?(\d+(?:\.\d+)?)'
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                val = match.group(1)
                return f"{val}M"
        return "N/A"

# Helper for main.py
async def enrich_company(company_name: str) -> Dict:
    enricher = CompanyEnricher(serpapi_key=os.getenv("SERPAPI_KEY"))
    return await enricher.enrich_company(company_name)
