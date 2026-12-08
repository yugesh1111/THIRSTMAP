"""Copy the live app and the exact pipeline code it runs into a folder GitHub Pages can serve.

Usage: python3 docs/app/make_bundle.py SITE/app
The app's py/ folder gets the unchanged `thirstmap` package, `generate.py` and `live.py`, plus a manifest.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = Path(__file__).resolve().parent


def main(dest):
    dest = Path(dest)
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for f in ("index.html", "worker.js"):
        shutil.copy(APP / f, dest / f)
    py = dest / "py"
    files = ["generate.py", "live.py"] + sorted(f"thirstmap/{p.name}" for p in (ROOT / "thirstmap").glob("*.py"))
    for f in files:
        src = APP / f if f == "live.py" else ROOT / f
        (py / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, py / f)
    (py / "manifest.json").write_text(json.dumps(files))
    print(f"{dest}: {len(files)} Python files")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/app")
