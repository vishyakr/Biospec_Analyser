import csv
import json

# Read the CSV (tries UTF-8 first, then Windows encoding)
try:
    with open("ingredients.csv", newline="", encoding="utf-8-sig") as f:
        raw = list(csv.DictReader(f))
except UnicodeDecodeError:
    with open("ingredients.csv", newline="", encoding="cp1252") as f:
        raw = list(csv.DictReader(f))

# Make column names lowercase and trim spaces
rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in raw]

print("Columns found:", list(rows[0].keys()) if rows else "none")

def to_number(x):
    try:
        return float(x)
    except ValueError:
        return None

for r in rows:
    for key in ("mw", "ph", "purity"):
        if key in r:
            r[key] = to_number(r[key])

with open("ingredients.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

print("Done. Wrote", len(rows), "rows to ingredients.json")