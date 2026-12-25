import base64
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scrapingbee import ScrapingBeeClient

client = ScrapingBeeClient(api_key=os.environ["SCRAPINGBEE_API_KEY"])
CONFIG = "newegg-ssds"  # saved request that holds the extract_rules

# Used only when the spec table has no endurance row but the text mentions the value.
AI_RULES = {
    "endurance_tb": {"description": "drive endurance (TBW) as a number of terabytes, null if not stated", "type": "number"}
}

ENDURANCE = re.compile(r"\bTBW\b|terabytes written", re.IGNORECASE)
BASELINE = Path("baseline.json")  # shares from a first run that you checked yourself
MAX_RISE = 0.20  # hold the data when a share rises by more than 20 points
RARELY_EMPTY = 0.02  # a baseline share of 2% or less gets the stricter limit below
MAX_RISE_RARE = 0.05  # 5 points
MAX_FAILED = 0.05  # above 5% failed requests, too few pages are left to judge the selectors
RESULTS = Path("results.jsonl")  # written only when a run passes the check
PAGES = Path("pages")  # screenshot and HTML of every page where a selector found nothing


def scrape(url, retries=3, **params):
    """Send one request through the saved configuration. Return the JSON and the credits charged."""
    response = client.html_api(url, params={"scraping_config": CONFIG, **params}, retries=retries, timeout=150)
    response.raise_for_status()
    return response.json(), int(response.headers["Spb-cost"])


def number(value):
    """Return the first number, or None. Reads 1,234.56 and 1.234,56."""
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"\d[\d.,]*", re.sub(r"\s", "", str(value or "")))
    if not match:
        return None
    digits = match.group().rstrip(".,")
    cut = max(digits.rfind("."), digits.rfind(","))
    # A lone separator before exactly 3 digits marks thousands, as in 1,299 or 1.299.
    if cut < 0 or (len(digits) - cut == 4 and not {".", ","} <= set(digits)):
        return float(re.sub(r"[.,]", "", digits))
    return float(re.sub(r"[.,]", "", digits[:cut]) + "." + digits[cut + 1 :])


def save_page(url, response):
    """Keep the screenshot and the HTML, so that you can see the exact page that gave an empty field."""
    PAGES.mkdir(exist_ok=True)
    name = re.sub(r"\W+", "-", url)[-100:]
    if response.get("screenshot"):
        (PAGES / f"{name}.png").write_bytes(base64.b64decode(response["screenshot"]))
    (PAGES / f"{name}.html").write_text(response["html"], encoding="utf-8")


def read_page(url):
    """Get the values, the HTML, and a screenshot in 1 request. If that fails, get the values alone."""
    try:
        response, credits = scrape(url, retries=1, json_response=True, add_html=True, screenshot=True)
        return response["body"], response, credits
    except Exception:
        page, credits = scrape(url)
        return page, None, credits


def extract(url):
    """Read the page with selectors, and call the AI only for an endurance value written in the text."""
    page, response, credits = read_page(url)
    row = {"url": url, "title": page["title"], "price": number(page["price"])}
    row |= {"read_mbps": number(page["read_speed"]), "endurance_tb": number(page["endurance"])}
    if response and not all(row.values()):
        save_page(url, response)
    if not row["title"]:
        return row, credits, "CHECK: no title"
    if row["endurance_tb"] is not None:
        return row, credits, "selectors"
    if not ENDURANCE.search(page["details"] or ""):
        return row, credits, "selectors, no value"
    answer, extra = scrape(url, ai_extract_rules=AI_RULES, ai_selector="#product-details")
    row["endurance_tb"] = number(answer["endurance_tb"])
    return row, credits + extra, "selectors + AI"


def run(url):
    """Keep one failed page from stopping the others."""
    try:
        return extract(url)
    except Exception as error:
        response = getattr(error, "response", None)
        reason = type(error).__name__ if response is None else f"HTTP {response.status_code}"
        return {"url": url, "error": reason}, 0, "failed"


def risen_shares(results):
    """Compare empty fields and AI use with the baseline. Return the shares that rose too much."""
    failed = sum(route == "failed" for _, _, route in results) / len(results)
    print(f"failed requests: {failed:.0%}")
    if failed > MAX_FAILED:
        return ["failed requests"]
    results = [result for result in results if result[2] != "failed"]
    pages = len(results)
    shares = {
        f"empty {field}": sum(row.get(field) in (None, "") for row, _, _ in results) / pages
        for field in ("title", "price", "read_mbps", "endurance_tb")
    }
    shares["sent to AI"] = sum(route == "selectors + AI" for _, _, route in results) / pages
    print(", ".join(f"{name}: {share:.0%}" for name, share in shares.items()))
    if not BASELINE.exists():
        BASELINE.write_text(json.dumps(shares))
    before = json.loads(BASELINE.read_text())
    risen = []
    for name, share in shares.items():
        limit = MAX_RISE_RARE if before[name] <= RARELY_EMPTY else MAX_RISE
        if round(share - before[name], 4) > limit:
            risen.append(name)
    return risen


if __name__ == "__main__":
    urls = sys.argv[1:]
    if not urls:
        sys.exit("Pass at least one product URL")
    results = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        for row, credits, route in pool.map(run, urls):
            results.append((row, credits, route))
            print(f"cost={credits} route={route:<19} {json.dumps(row, ensure_ascii=False)}")
    print(f"total: {sum(credits for _, credits, _ in results)} credits for {len(urls)} pages")
    risen = risen_shares(results)
    if risen:
        sys.exit("HOLD: " + ", ".join(risen))
    rows = [json.dumps(row, ensure_ascii=False) for row, _, route in results if route != "failed"]
    RESULTS.write_text("\n".join(rows) + "\n", encoding="utf-8")
