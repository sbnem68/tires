#!/usr/bin/env python3
"""Fail when a folder or an image is missing from the image logs (see docs/IMAGE_LOG.md)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif", ".ico")

files = subprocess.check_output(
    ["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, text=True
).splitlines()
register = (ROOT / "docs" / "IMAGE_LOG.md").read_text(encoding="utf-8")
problems = []
for folder in sorted({os.path.dirname(f) or "." for f in files}):
    if f"| `{folder}` |" not in register:
        problems.append(f"{folder}: no row in docs/IMAGE_LOG.md")
for name in files:
    if name.lower().endswith(IMAGES):
        log = ROOT / os.path.dirname(name) / "IMAGE_LOG.md"
        if not log.exists() or f"`{os.path.basename(name)}`" not in log.read_text(encoding="utf-8"):
            problems.append(f"{name}: not listed in its folder's IMAGE_LOG.md")

for problem in problems:
    print(f"FAIL: {problem}")
print("Image logs complete." if not problems else f"{len(problems)} problem(s).")
sys.exit(1 if problems else 0)
