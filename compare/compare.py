"""Read the same pages with selectors and with AI, and print the values that differ."""
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scrapingbee import ScrapingBeeClient

client = ScrapingBeeClient(api_key=os.environ["SCRAPINGBEE_API_KEY"])
FETCH = {"render_js": False}  # the fetch settings that work for your template
RULES = json.loads(Path("rules.json").read_text())
FIELDS = json.loads(Path("fields.json").read_text())


def read(url, **rules):
    """Send one request. Return the extracted values and the credits charged."""
    response = client.html_api(url, params={**FETCH, **rules}, retries=3, timeout=150)
    response.raise_for_status()
    return response.json(), int(response.headers["Spb-cost"])


def clean(field, value):
    """Make 2 answers comparable. Numbers lose currency signs, and texts lose case and extra spaces."""
    text = ", ".join(value) if isinstance(value, list) else str("" if value is None else value)
    if FIELDS[field]["type"] == "number":
        match = re.search(r"\d[\d,]*(?:\.\d+)?", re.sub(r"\s", "", text))
        return float(match.group().replace(",", "")) if match else None
    return " ".join(text.split()).casefold() or None


def compare(url):
    """Read one page both ways. Return each field with its 2 values, and the credits charged."""
    try:
        selectors, cost = read(url, extract_rules=RULES)
        ai, ai_cost = read(url, ai_extract_rules=FIELDS)
    except Exception as error:
        print(f"{url} failed: {type(error).__name__}")
        return url, [], 0
    return url, [(f, clean(f, selectors.get(f)), clean(f, ai.get(f))) for f in FIELDS], cost + ai_cost


urls = Path("urls.txt").read_text().split()
with ThreadPoolExecutor(max_workers=10) as pool:
    results = list(pool.map(compare, urls))
values = [(url, *pair) for url, pairs, _ in results for pair in pairs]
different = [value for value in values if value[2] != value[3]]
empty = sorted(f"{field} {url}" for url, field, selector, ai in values if selector is None and ai is None)
for url, field, selector_value, ai_value in different:
    print(f"{url} {field}: selectors={selector_value} AI={ai_value}")
Path("empty_in_both.txt").write_text("\n".join(empty))
print(f"{len(values)} values, {len(different)} different, {len(empty)} empty in both")
print(f"{sum(cost for _, _, cost in results)} credits")
