"""Compare the pipeline with AI extraction on 20 random products."""
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from hybrid import AI_RULES, extract, number, scrape


def compare(url):
    """Read one product both ways. Return the 2 endurance values."""
    row, _, _ = extract(url)
    answer, _ = scrape(url, ai_extract_rules=AI_RULES, ai_selector="#product-details")
    return url, row["endurance_tb"], number(answer["endurance_tb"])


urls = Path("ssds.txt").read_text().split()
sample = random.sample(urls, min(20, len(urls)))
with ThreadPoolExecutor(max_workers=10) as pool:
    different = [result for result in pool.map(compare, sample) if result[1] != result[2]]
print(f"checked {len(sample)} products, {len(different)} different")
for url, selector_value, ai_value in different:
    print(f"{url} pipeline={selector_value} AI={ai_value}")
