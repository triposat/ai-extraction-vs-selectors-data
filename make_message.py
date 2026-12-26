import json
from pathlib import Path

from trim import trim

# Describe the same fields that answers.json has.
FIELDS = {"price": "current price in US dollars", "rating": "average rating out of 5, with its decimal"}
answers = json.loads(Path("answers.json").read_text(encoding="utf-8"))

parts = ["Fields:\n" + json.dumps(FIELDS)]
for i, (name, values) in enumerate(answers.items(), 1):
    page = trim(Path(name).read_text(encoding="utf-8"))
    parts.append(f"Sample page {i} HTML:\n{page}\n\nCorrect values for sample page {i}:\n{json.dumps(values)}")
message = "\n\n".join(parts)
Path("message.txt").write_text(message, encoding="utf-8")
print(f"message.txt: {len(message)} characters")
