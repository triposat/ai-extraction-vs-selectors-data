"""Find where a page keeps its values as JSON. Print the paths that hold the right value on every sample page."""
import json
import re
import sys
from pathlib import Path

from lxml import html


def flatten(data, path=""):
    """Turn nested JSON into pairs of path and value. Also open JSON that is stored as a string."""
    if isinstance(data, str) and data[:1] in ("{", "["):
        try:
            data = json.loads(data)
        except ValueError:
            pass
    if isinstance(data, (dict, list)):
        items = data.items() if isinstance(data, dict) else enumerate(data)
        for key, value in items:
            yield from flatten(value, f"{path}[{key!r}]")
    elif data not in (None, ""):
        yield path, data


def page_values(page_html):
    """Read every JSON object in the scripts of a page."""
    decoder, values = json.JSONDecoder(), {}
    for script in html.fromstring(page_html.encode("utf8"), parser=html.HTMLParser(encoding="utf8")).xpath("//script"):
        text, position = script.text or "", 0
        while (start := re.compile(r"[{\[]").search(text, position)):
            try:
                data, position = decoder.raw_decode(text, start.start())
            except ValueError:
                position = start.start() + 1
                continue
            for path, value in flatten(data):
                values.setdefault(path, value)
    return values


def same(found, expected):
    """Compare as numbers when the expected value is a number, else as text."""
    if isinstance(expected, (int, float)):
        match = re.search(r"\d[\d,]*(?:\.\d+)?", str(found))
        return bool(match) and float(match.group().replace(",", "")) == float(expected)
    return " ".join(str(found).split()).casefold() == " ".join(str(expected).split()).casefold()


def find(samples):
    """samples: list of (page_html, {field: correct value}). Return {field: [paths]}."""
    pages = [(page_values(page), answers) for page, answers in samples]
    return {
        field: [path for path in pages[0][0] if all(path in v and same(v[path], a[field]) for v, a in pages)]
        for field in pages[0][1]
    }


if __name__ == "__main__":
    answers = json.loads(Path("answers.json").read_text())  # {"page1.html": {"price": 149.99}, ...}
    for field, paths in find([(Path(name).read_text(), known) for name, known in answers.items()]).items():
        print(field, *sorted(paths, key=len)[:5] or ["no path"], sep="\n  ")
