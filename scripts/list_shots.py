"""Print the shot names in make_samples.py as a JSON array, for the workflow matrix."""
import json
import re

src = open("scripts/make_samples.py", encoding="utf-8").read()
shots = re.findall(r'\("(\d\d_[A-Za-z0-9_]+)",', src)
if not shots:
    raise SystemExit("no shots found in scripts/make_samples.py")
print(json.dumps(shots))
