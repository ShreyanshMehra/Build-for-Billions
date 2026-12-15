"""Offline calibration and benchmarking commands."""
import argparse
import json
from pathlib import Path
import evaluation as ev

p = argparse.ArgumentParser()
sub = p.add_subparsers(dest="command", required=True)
for command in ("check", "calibrate", "benchmark"):
    s = sub.add_parser(command)
    s.add_argument("directory", type=Path)
    if command == "benchmark":
        s.add_argument("--settings", type=Path, required=True)
a = p.parse_args()
if a.command == "check":
    result = ev.check_split(a.directory)
elif a.command == "calibrate":
    result = ev.calibrate(a.directory)
else:
    result = ev.benchmark(a.directory, **json.loads(a.settings.read_text(encoding="utf-8")))
print(json.dumps(result, indent=2))
