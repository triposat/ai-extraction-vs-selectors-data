import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scrapingbee import ScrapingBeeClient

client = ScrapingBeeClient(api_key=os.environ["SCRAPINGBEE_API_KEY"])
FETCH = {"render_js": False}  # the fetch settings that work for your template
FIELDS = json.loads(Path("fields.json").read_text(encoding="utf-8"))


def read(url):
    """Read one page with AI. A page that fails returns its error."""
    try:
        response = client.html_api(url, params={**FETCH, "ai_extract_rules": FIELDS}, retries=3, timeout=150)
        response.raise_for_status()
        return {"url": url, **response.json()}
    except Exception as error:
        return {"url": url, "error": type(error).__name__}


urls = Path("urls.txt").read_text(encoding="utf-8").split()
with ThreadPoolExecutor(max_workers=10) as pool:
    rows = list(pool.map(read, urls))
Path("ai_results.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
print(f"{len(rows)} pages, {sum('error' in row for row in rows)} failed")
for field in FIELDS:
    print(f"empty {field}: {sum(row.get(field) in (None, '') for row in rows if 'error' not in row)}")
