# AI extraction and AI-written selectors: test data

Data behind the ScrapingBee guide "AI Extraction or AI-Written Selectors? Cost per 1,000 Pages". Test date: 2026-12-22.

Run `python score.py` to reproduce the accuracy figures. It needs only Python.

## Method

- 100 pages, 20 from each of 5 sites. The first 3 pages of each site (`_00` to `_02`) were samples for writing selectors. The other 85 pages were used only for scoring.
- 41 more pages from the same sites were tested afterwards. That test covers fields shown as page text. It leaves out Newegg ratings and exact BBC publication times, which the pages store in attributes and metadata.
- gpt-6-luna and gpt-6.2-sol ran at low reasoning effort with the field descriptions in `fields.json`. gpt-6-luna ran twice on each input, and gpt-6.2-sol ran once. The guide uses the first run.
- gpt-6.2-sol at medium reasoning effort wrote 3 separate rule sets from 1 sample page and 3 from 3 sample pages.
- gpt-6-luna also wrote 3 rule sets from the same 3 samples, and gpt-6.2-sol wrote 3 from 5 samples. `score.py` scores the 5-sample sets on the same 85 pages, so 2 of their 5 samples per site are included.
- The `article_prompt` sets come from gpt-6-luna with the exact prompt in the guide. They can be sent to `extract_rules` without changes.
- For the 41 pages, `ai_extract_rules` used the descriptions in `new_pages_fields.json`. They were rewritten after the first test, before these pages were fetched.
- The repair test used Wayback Machine copies over 18 months, with up to 3 copies per site and date. Claude Sonnet 5.6 wrote rules from 3 archived pages per site, and the rules ran on every later copy. When a field stopped working for good, the model wrote new rules from the next 3 pages. The test ran 3 times, and each run needed the same number of repairs. `breaks.json` shows the first run.
- The Adafruit rules were written by Claude Sonnet 5.6 from 3 other product pages. Run `python compare.py` in the `compare` folder to repeat that test. It uses about 140 ScrapingBee credits.

## Files

| File | Content |
|---|---|
| `urls.json`, `new_pages_urls.json` | Page URLs |
| `fields.json`, `new_pages_fields.json` | Field names, descriptions, and types |
| `answers.json`, `new_pages_answers.json` | Checked values. A list holds accepted alternatives, or all names for `authors` |
| `rules/` | The generated selectors |
| `results/` | Values returned by each method, with token counts for the LLM runs |
| `breaks.json` | Weeks followed and repairs for each site, with the dates and fields |
| `page_data.json` | JSON paths chosen from the 3 oldest archived pages, and how many later pages they read correctly |
| `page_data_first.json` | The repair test repeated with JSON-LD and other embedded JSON before selectors, in both orders |
| `page_data.py` | Reads a Newegg price and rating from the embedded JSON with `find_path.py` |
| `extra_tests.json` | Results of the smaller tests in the guide |
| `find_path.py` | Finds the JSON paths that hold known values on 3 saved pages |
| `price_check.json` | 53 current prices read with selectors and with `ai_extract_rules` on new IKEA, Rightmove, and Adafruit pages |
| `trim.py` | The HTML trimming function from the guide |
| `make_message.py` | Joins 3 saved pages, `answers.json`, and the fields into `message.txt` for an LLM |
| `compare/ai_many.py` | Reads every URL in `compare/urls.txt` with AI extraction, using `compare/fields.json` |
| `pipeline/` | The Newegg pipeline, its extract rules, an older audit script, and the 20 product URLs |
| `compare/` | The comparison script from the guide, with rules, field descriptions, and URLs for 20 Adafruit product pages |

`trim.py`, `make_message.py`, and `find_path.py` need `lxml`. For `find_path.py`, save 3 pages as HTML and their known values in `answers.json`, for example `{"page1.html": {"price": 135.98}}`. Copy `find_path.py`, `trim.py`, and `make_message.py` to an empty folder first, because this one has its own `answers.json`. The pipeline and `compare/` need `scrapingbee` 2.2.0 and a ScrapingBee API key in `SCRAPINGBEE_API_KEY`. The pipeline also needs a saved request named `newegg-ssds`. Create it in the ScrapingBee dashboard with JavaScript rendering on and the rules from `pipeline/extract_rules.json`.

The pages change over time, so new requests can return different values. Page HTML is not included.
