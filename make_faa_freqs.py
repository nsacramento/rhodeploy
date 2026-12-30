"""Rebuild the frequency copy that ships with Rho: python make_faa_freqs.py path/to/FRQ.csv"""
import gzip
import json
import sys

sys.path.insert(0, ".")
from rho.modules.comms import _BUNDLED, _usable, parse_faa

data = parse_faa(open(sys.argv[1], encoding="latin-1").read())
assert _usable(data), "This file doesn't look right"
with gzip.GzipFile(_BUNDLED, "wb", 9, mtime=0) as f:
    f.write(json.dumps(data, separators=(",", ":"), sort_keys=True).encode())
print("Saved", data["effective"], len(data["airports"]), "airports")
