"""Score the saved results against the answer key. Needs only the standard library."""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent


def load(name):
    return json.loads((HERE / name).read_text())


def clean(value):
    text = re.sub(r"[\s\"”″]+", " ", str(value)).strip().casefold()
    return re.sub(r"\W", "", re.sub(r"(?<=\d) in$", "", text))


def number(value):
    match = re.search(r"\d[\d,]*(?:\.\d+)?", re.sub(r"(?<=\d)\s+(?=[.,]\d)", "", str(value)))
    return float(match.group().replace(",", "")) if match else None


def right(field, kind, value, answer):
    """Compare one value. An answer list holds accepted alternatives, or all names for authors."""
    if value in ("", [], "null", "None"):
        value = None
    if field == "authors":
        names = [clean(n) for n in re.split(r",| and |\|", str(value)) if n.strip()] if value else None
        return names == ([clean(n) for n in answer] if answer else None)
    if field == "published":
        return value is not None and str(value)[:19].replace(" ", "T") == answer[:19]
    for option in answer if isinstance(answer, list) else [answer]:
        if option is None or value is None:
            if option is value:
                return True
        elif kind == "number":
            if number(value) is not None and abs(number(value) - float(option)) < 0.005:
                return True
        elif clean(value) == clean(option):
            return True
    return False


def score(file, answers, fields, pages):
    results = load(f"results/{file}")
    checks = [
        right(field, spec["type"], results[page]["values"].get(field), answers[page][field])
        for page in pages
        for field, spec in fields[page.rsplit("_", 1)[0]].items()
    ]
    print(f"{file[:-5]:<46} {sum(checks)} of {len(checks)}  {sum(checks) / len(checks):.1%}")


files = sorted(path.name for path in (HERE / "results").glob("*.json"))
answers = load("answers.json")
print("85 pages that were not used to write rules")
for file in files:
    if not file.startswith("new_pages"):
        score(file, answers, load("fields.json"), [p for p in answers if int(p[-2:]) >= 3])
answers = load("new_pages_answers.json")
print("\n41 new pages, fields shown as page text")
for file in files:
    if file.startswith("new_pages"):
        score(file, answers, load("new_pages_fields.json"), list(answers))
