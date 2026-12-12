from dataclasses import dataclass
import sys
import time
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from jobspy import scrape_jobs
import pandas as pd
import requests

from config import (
    COUNTRY_INDEED,
    DEFAULT_SEARCH_QUERIES,
    DESCRIPTION_DELAY_SECONDS,
    DESCRIPTION_RETRY_DELAY_SECONDS,
    FETCH_DESCRIPTION,
    HOURS_OLD,
    QUERY_DELAY_SECONDS,
    RESULTS_PER_QUERY,
    SITES,
)
from storage import make_offer_pair

_LINKEDIN_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,pl;q=0.8",
}


@dataclass
class RawOffer:
    """Normalized job listing collected from a job board."""

    title: str
    company: str
    location: str
    date_posted: str
    job_url: str
    source: str
    description: str


def _clean_text(value) -> str:
    """Convert None or pandas NaN values safely into a stripped string."""
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def collect_offers(
    queries: list[tuple[str, str]] | None = None,
    hours_old: int = HOURS_OLD,
    results_per_query: int = RESULTS_PER_QUERY,
) -> list[RawOffer]:
    """Collect and deduplicate recent job offers across configured queries and sites."""
    active_queries = queries if queries is not None else DEFAULT_SEARCH_QUERIES
    offers: list[RawOffer] = []
    seen_urls: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()

    for idx, (query, location) in enumerate(active_queries):
        print(f"Querying '{query}' in '{location}'...")
        try:
            # LinkedIn descriptions are fetched sequentially after deduplication to avoid 429 bursts;
            # Indeed and Google Jobs return descriptions regardless of fetch_description.
            df = scrape_jobs(
                site_name=SITES,
                search_term=query,
                location=location,
                results_wanted=results_per_query,
                hours_old=hours_old,
                country_indeed=COUNTRY_INDEED,
                fetch_description=False,
                verbose=0,
            )
        except Exception as exc:
            print(f"  [!] Query failed for '{query}' ({location}): {exc}")
        else:
            if df is not None and not df.empty:
                for _, row in df.iterrows():
                    title = _clean_text(row.get("title"))
                    company = _clean_text(row.get("company"))
                    job_url = _clean_text(row.get("job_url"))
                    pair = make_offer_pair(title, company)

                    if job_url and job_url in seen_urls:
                        continue
                    if pair[0] and pair[1] and pair in seen_pairs:
                        continue

                    if job_url:
                        seen_urls.add(job_url)
                    if pair[0] and pair[1]:
                        seen_pairs.add(pair)

                    offers.append(
                        RawOffer(
                            title=title,
                            company=company,
                            location=_clean_text(row.get("location")),
                            date_posted=_clean_text(row.get("date_posted")),
                            job_url=job_url,
                            source=_clean_text(row.get("site")),
                            description=_clean_text(row.get("description")),
                        )
                    )

        # Short pause between queries to avoid triggering rate limits
        if idx < len(active_queries) - 1:
            time.sleep(QUERY_DELAY_SECONDS)

    return offers


def _parse_linkedin_description(html: str) -> str:
    """Extract clean job description text from a LinkedIn job page HTML."""
    soup = BeautifulSoup(html, "html.parser")
    div = soup.find("div", class_="show-more-less-html__markup") or soup.find(
        "div", class_="description__text"
    )
    if not div:
        return ""
    return "\n".join(line.strip() for line in div.get_text("\n").splitlines() if line.strip())


def _fetch_linkedin_description(session: requests.Session, url: str) -> str:
    """Fetch a single LinkedIn job page with a single polite retry on HTTP 429."""
    for attempt in range(2):
        try:
            response = session.get(url, timeout=15)
        except requests.RequestException as exc:
            print(f"  [!] Request error fetching {url}: {exc}")
            return ""

        if response.status_code == 429:
            if attempt == 0:
                print(
                    f"  [!] HTTP 429 for {url}; retrying in {DESCRIPTION_RETRY_DELAY_SECONDS}s..."
                )
                time.sleep(DESCRIPTION_RETRY_DELAY_SECONDS)
                continue
            return ""

        if response.status_code != 200:
            return ""

        final_path = urlparse(response.url).path
        if not final_path.startswith("/jobs/view/"):
            return ""

        return _parse_linkedin_description(response.text)

    return ""


def fetch_missing_descriptions(offers: list[RawOffer]) -> int:
    """Sequentially fetch missing LinkedIn descriptions for deduplicated unseen offers."""
    if not FETCH_DESCRIPTION:
        return 0

    targets = [
        offer
        for offer in offers
        if not offer.description.strip() and "linkedin.com/jobs/view" in offer.job_url
    ]
    if not targets:
        return 0

    print(f"Fetching missing LinkedIn descriptions sequentially for {len(targets)} new offer(s)...")
    fetched = 0
    with requests.Session() as session:
        session.headers.update(_LINKEDIN_HEADERS)
        for idx, offer in enumerate(targets):
            text = _fetch_linkedin_description(session, offer.job_url)
            if text:
                offer.description = text
                fetched += 1
            if idx < len(targets) - 1:
                time.sleep(DESCRIPTION_DELAY_SECONDS)

    print(f"Fetched {fetched}/{len(targets)} missing LinkedIn description(s).")
    return fetched


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    collected = collect_offers()
    print(f"\nCollected {len(collected)} unique recent offers:\n")
    for i, offer in enumerate(collected, start=1):
        print(
            f"{i}. {offer.title} | {offer.company} | {offer.location} "
            f"[{offer.source}, posted: {offer.date_posted or 'unknown'}, desc_len: {len(offer.description)}]\n"
            f"   URL: {offer.job_url}"
        )
