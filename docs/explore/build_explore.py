"""Build the dataset explorer (served at /explore/) from the released dataset.

Usage: python3 docs/explore/build_explore.py DATASET_DIR OUT_DIR
  DATASET_DIR  the unzipped release (holds scenes/ and tasks.jsonl)
  OUT_DIR      e.g. site/explore
Writes OUT_DIR/index.html, OUT_DIR/data/index.json, every scene image as WebP at full
resolution (OUT_DIR/data/img/<scene>/<style>[_reveal].webp) and one thumbnail per scene.
Run by .github/workflows/demo-pages.yml after it downloads the dataset-v1.0 release.
"""
import json
import shutil
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
STYLES = ("satellite", "map", "thermal")
TERRAIN = {"navi_mumbai": "Navi Mumbai", "hyderabad": "Hyderabad", "pune": "Pune", "chennai": "Chennai"}


def show(q):
    a = q["answer"]
    if isinstance(a, list):
        return ", ".join(map(str, a)) if a else "none"
    if "tolerance" in q and isinstance(a, (int, float)):
        return f"{a} (within {q['tolerance']})"
    return str(a)


def questions(key):
    return [{"id": q["id"], "skill": q["skill"], "styles": q["styles"], "question": q["question"], "a": show(q)}
            for q in key["questions"]]


def convert(job):
    src, dst, size = job
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    if size:
        im.thumbnail((size, size * 2), Image.LANCZOS)
        im.save(dst, "WEBP", quality=72, method=5)
    else:
        im.save(dst, "WEBP", quality=82, method=4)
    return dst.stat().st_size


def main(ds, out):
    ds, out = Path(ds), Path(out)
    scenes = ds / "scenes"
    ntasks = Counter(json.loads(l)["scene_id"] for l in (ds / "tasks.jsonl").read_text().splitlines() if l.strip())
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "index.html", out / "index.html")
    jobs, rows = [], []
    for d in sorted(p for p in scenes.iterdir() if p.is_dir() and not p.name.endswith("_cf")):
        key = json.loads((d / "answer_key.json").read_text())
        styles = [s for s in STYLES if (d / f"{s}.png").exists()]
        terrain = key.get("terrain") or "synthetic"
        title = f"{TERRAIN[terrain]}, scene {key['seed']}" if terrain in TERRAIN else f"Scene {key['seed']}"
        row = {"id": d.name, "title": title, "seed": key["seed"], "level": key["level"], "terrain": terrain,
               "credit": key.get("credit"), "styles": styles, "q": questions(key), "tasks": ntasks[d.name]}
        folders = [d]
        tw = scenes / (d.name + "_cf")
        if tw.is_dir():
            tk = json.loads((tw / "answer_key.json").read_text())
            row["twin"] = {"id": tw.name, "kind": tk.get("cf_kind", ""), "change": tk.get("cf_change", ""),
                           "styles": [s for s in STYLES if (tw / f"{s}.png").exists()], "q": questions(tk)}
            row["tasks"] += ntasks[tw.name]
            folders.append(tw)
        for f in folders:
            for png in f.glob("*.png"):
                jobs.append((png, out / "data/img" / f.name / (png.stem + ".webp"), 0))
        jobs.append((d / f"{styles[0]}.png", out / "data/thumb" / f"{d.name}.webp", 300))
        rows.append(row)
    order = {"synthetic": 0}
    rows.sort(key=lambda r: (r["level"], order.get(r["terrain"], 1), r["terrain"], r["seed"]))
    with ProcessPoolExecutor() as ex:
        total = sum(ex.map(convert, jobs, chunksize=8))
    n_img = sum(1 for j in jobs if not j[2])
    (out / "data").mkdir(exist_ok=True)
    (out / "data/index.json").write_text(json.dumps({"scenes": rows, "images": n_img}, separators=(",", ":")))
    print(f"explore: {len(rows)} scenes, {sum(r['tasks'] for r in rows)} tasks, {n_img} images, {total / 1e6:.0f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
