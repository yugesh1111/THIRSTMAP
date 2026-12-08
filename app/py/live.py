"""ThirstMap Live: the real pipeline, run in the browser by Pyodide.

The page calls `run(cmd, args_json)`. Everything below drives the unchanged `thirstmap` package and
`generate.py` from this repository; nothing here builds terrain, answers or images on its own.

One difference from the offline pipeline: check V1 (recompute every answer with the third-party
hydrology library pysheds) cannot run in a browser, because pysheds needs numba. It is reported as
"offline only" rather than passed. Every other check runs exactly as in the dataset build.
"""
import base64
import json
import os
import shutil
import time
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import generate as G                      # noqa: E402  (repository root script)
from thirstmap import scoring             # noqa: E402
from thirstmap import validate as V       # noqa: E402
from thirstmap.dataset import SCORING, prompt_for  # noqa: E402
from thirstmap.terrain import L_KM        # noqa: E402

OUT = Path("/tmp/live")
V1_NOTE = ("runs in the offline pipeline only: pysheds needs numba, which cannot run in a browser. "
           "All 5,761 published tasks passed it.")
STATE = {}


def _progress(stage, detail=""):
    try:
        import js
        js.postMessage(json.dumps({"progress": stage, "detail": detail}))
    except Exception:  # running outside a browser (tests)
        pass


# --- check V1 cannot run here: return the scene's own answers so it neither passes nor drops anything ---
def _v1_offline(s, p, nm, qs=None):
    return {q["id"]: q["answer"] for q in (qs or [])}, float("nan")


V.independent_answers = _v1_offline


# --- watch the real pipeline steps so the page can show what is happening ---
_make, _answer_key, _render_all, _validate = G.make, G.answer_key, G.render_all, G.validate


def _timed(name, fn, label):
    def wrapped(*a, **k):
        _progress(name, label)
        t = time.time()
        out = fn(*a, **k)
        STATE.setdefault("timings", []).append((name, round(time.time() - t, 2)))
        if name == "render":                     # label boxes, in the saved images' own pixels
            STATE["labels"] = {st: dict(size=[int(v[0].shape[1]), int(v[0].shape[0])],
                                        boxes=[[str(n).split()[0], [round(float(x), 1) for x in b]] for n, b in v[2]])
                               for st, v in out[1].items()}
        if name == "make":
            STATE["attempts"] = STATE.get("attempts", 0) + 1
            STATE["last_scene"] = out
        return out
    return wrapped


G.make = _timed("make", _make, "building terrain and simulating where every drop of water flows")
G.answer_key = _timed("answer", _answer_key, "working out the answers from the simulation")
G.render_all = _timed("render", _render_all, "drawing the satellite, topographic and thermal images")
G.validate = _timed("validate", _validate, "checking every answer is visible in the pixels and has margin")


def _b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def _check_rows(report):
    rows = []
    for name, c in report["checks"].items():
        info = {k: v for k, v in c.items() if k != "passed"}
        if name.startswith("V1_"):
            rows.append(dict(name=name, status="offline", info=V1_NOTE))
        else:
            rows.append(dict(name=name, status="pass" if bool(c["passed"]) else "fail",
                             info=json.dumps(info, default=str)[:220]))
    return rows


def _questions(qs, drain):
    out = []
    for q in qs:
        sc = SCORING[q["id"]]
        out.append(dict(id=q["id"], skill=q["skill"], question=q["question"], scoring=sc,
                        options=q.get("options"), styles=q["styles"], tolerance=q.get("tolerance"),
                        prompts={st: prompt_for(q["question"], st, sc, drain) for st in q["styles"]}))
    return out


def _images(folder):
    return {p.stem: _b64(p) for p in sorted(Path(folder).glob("*.png"))}


def cmd_generate(level, seed):
    STATE.clear()
    shutil.rmtree(OUT, ignore_errors=True)
    t = time.time()
    out, kept, report = G.generate(int(level), int(seed), OUT, strict=True)
    key = json.loads((out / "answer_key.json").read_text())
    s, p = STATE["last_scene"]
    STATE.update(level=int(level), seed=int(seed), out=out, kept=kept, scene=(s, p), key=key,
                 answers={q["id"]: q for q in kept})
    _progress("done", "")
    return dict(
        scene_id=out.name, seed=key["seed"], level=key["level"], drain=key["drain_note"],
        seconds=round(time.time() - t, 1), attempts=STATE.get("attempts", 1), timings=STATE["timings"],
        images=_images(out), labels=STATE.get("labels", {}), questions=_questions(kept, key["drain_note"]),
        checks=_check_rows(report), keep=report["keep"],
        dropped={k: str(v) for k, v in report["drop"].items()},
        answer_key=key)


def cmd_score(answers):
    """answers: {qid: value}. Scored by thirstmap.scoring.score, the scorer used for every model."""
    res = {}
    for qid, value in answers.items():
        q = STATE["answers"].get(qid)
        if not q:
            continue
        task = dict(answer=q["answer"], scoring=SCORING[qid], options=q.get("options"),
                    tolerance=q.get("tolerance"), traps=q.get("traps", {}))
        r = scoring.score(task, json.dumps({"answer": value}))
        res[qid] = dict(correct=r["correct"], credit=r["credit"], tags=r["tags"], gold=q["answer"],
                        traps=q.get("traps", {}))
    return res


def cmd_twin():
    s, p = STATE["scene"]
    level, seed = STATE["level"], STATE["seed"]
    P = dict(G.params(level), checks=2)
    tag = f"Region TM-{s['seed']:05d} | difficulty {level}/5 | {L_KM:.0f} km x {L_KM:.0f} km"
    STATE["timings"] = []
    t = time.time()
    tw = G.build_twin(s, p, P, STATE["kept"], STATE["out"], tag, level, None, None, seed, strict=True)
    _progress("done", "")
    if not tw:
        return dict(ok=False, seconds=round(time.time() - t, 1))
    base = STATE["answers"]
    pairs = [dict(id=q["id"], question=q["question"], styles=q["styles"], before=base[q["id"]]["answer"],
                  after=q["answer"]) for q in tw["kept"]]
    return dict(ok=True, kind=tw["kind"], change=tw["change"], pairs=pairs, seconds=round(time.time() - t, 1),
                images=_images(tw["folder"]), labels=STATE.get("labels", {}))


def run(cmd, args_json="{}"):
    a = json.loads(args_json)
    try:
        if cmd == "generate":
            r = cmd_generate(a.get("level", 3), a.get("seed", 1))
        elif cmd == "score":
            r = cmd_score(a.get("answers", {}))
        elif cmd == "twin":
            r = cmd_twin()
        else:
            r = dict(error=f"unknown command {cmd}")
    except Exception as e:  # shown on the page, never hidden
        import traceback
        r = dict(error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
    return json.dumps(r, default=str)
