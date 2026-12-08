"""Give every page of the published site one look and one navigation.

Usage: python3 docs/site/unify.py SITE
Run by .github/workflows/demo-pages.yml after the pages are copied into SITE. It
  - copies theme.css and site.js into SITE/_site/ and the walkthrough GIFs into SITE/gifs/;
  - links the theme, fonts and site script into every page (home, build a task, beyond answers,
    leaderboard, human test, film), so each keeps its content but shares the header and the look;
  - adds the hero buttons and the step-by-step GIF walkthrough to the home page.
The generators (build_demo.py, build_leaderboard.py, human_eval.py, beyond_answers.py) are untouched.
"""
import hashlib
import html
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap">')

# The README's step-by-step walkthrough, one GIF per step (docs/gifs/walkthrough/).
STEPS = [
    ("0_run_all_quick.gif", "Run everything with one command",
     "<code>./run_all.sh --quick</code> runs the tests, builds a small dataset, scores the baselines, runs the eye exam, "
     "writes the validation report, rebuilds scenes from their seeds and makes these pages: 82 seconds on a laptop, no API key.",
     "https://github.com/yugesh1111/THIRSTMAP#quick-start", "Quick start"),
    ("1_how_a_task_is_made.gif", "Build a task",
     "The code raises the terrain, simulates where every drop of water flows, then places a data centre, its outfall, villages "
     "and traps. Because the code built the scene, it already knows the answer.", "app/", "Build one now"),
    ("2_variation.gif", "Vary it",
     "Every scene is drawn three ways (satellite, topographic map, thermal), at five difficulty levels, and on real terrain "
     "for four Indian data-centre cities.", "", ""),
    ("3_validation.gif", "Check every answer independently",
     "A second hydrology library recomputes the flow, and the answer path must be visible in the image's own pixels. "
     "A question that fails any check is dropped, never edited.",
     "https://github.com/yugesh1111/THIRSTMAP/blob/main/docs/VALIDATION_REPORT.md", "Validation report"),
    ("4_results.gif", "Test the models",
     "The open models score at chance. Gemini 3.5 Flash gets 77%. Hide the image and Gemini 3.1 Flash-Lite drops from 48% "
     "to 15%: the questions need the picture.", "#results", "See the results"),
    ("5_twins.gif", "Catch answers given from habit",
     "Each scene has a twin with one small change, so the right answer has to change too. Gemini answered the original right, "
     "then gave the same answer on the twin. Across 19 pairs the best model got both halves right only 6 times.", "", ""),
    ("6_score_your_model.gif", "Score your own model",
     "Download the question pack, run any model, and drop its replies on the leaderboard. Your browser scores them with the "
     "same rules and builds the same report card. The file never leaves your computer.", "leaderboard/", "Open the leaderboard"),
    ("7_human_test.gif", "Take the test yourself",
     "The human test asks the same 32 questions the models answered, including every before-and-after pair.",
     "human/", "Take the human test"),
    ("8_beyond_right_answers.gif", "Look past the right answer",
     "Models draw the water's route, scored cell by cell: 8 replies followed the water but named the wrong villages. "
     "Under a cloud that hides the deciding stretch, models made up an answer 34 times out of 42.",
     "beyond.html", "Beyond right answers"),
]


def walkthrough():
    items = "".join(
        f'<li><button type="button" role="tab" data-gif="{g}" data-alt="{html.escape(t)}: screen recording" '
        f'data-text="{html.escape(x)}" data-link="{l}" data-linktext="{html.escape(lt)}">'
        f'<span class="n">{i}</span><span class="t">{html.escape(t)}</span></button></li>'
        for i, (g, t, x, l, lt) in enumerate(STEPS))
    return f'''<section class="tm-walk" id="walkthrough"><div class="wrap">
<h2>How it works, step by step</h2>
<p class="intro">Nine short recordings of the real thing: a timed run of the pipeline, the live pages and the dataset's own images. Pick a step.</p>
<div class="grid"><ol class="tm-steps" role="tablist" aria-label="Steps">{items}</ol>
<div class="tm-stage"><div class="tm-gif"><img alt="" src=""></div><div class="tm-cap" aria-live="polite"></div>
<div class="tm-pn"><button type="button" data-prev>Previous step</button><button type="button" data-next>Next step</button></div></div></div>
</div></section>'''


BUILD = ('<section class="tm-build" id="build"><div class="wrap"><h2>Build a brand-new task, right here</h2>'
         '<p class="intro">This is ThirstMap\'s own Python code, running live in your browser. It raises a landscape nobody has seen, '
         'follows every drop of water, draws it three ways and checks every question. Then it\'s your turn.</p>'
         '<iframe class="tm-frame" src="app/?embed=1" title="ThirstMap task builder, running in your browser"></iframe>'
         '<p class="tm-small">Prefer it on its own page? <a href="app/">Open the task builder full screen</a>.</p></div></section>')

FACTS = ('<ul class="facts">'
         '<li><a class="fact" href="explore/"><b>5,779</b><span>test images, each answer computed by a water simulation, none labelled by hand</span></a></li>'
         '<li><a class="fact" href="explore/#terrain=real"><b>310</b><span>landscapes: 250 generated, 60 on real terrain from 4 Indian cities</span></a></li>'
         '<li><a class="fact" href="explore/#twins=1"><b>730</b><span>twin pairs: move one outfall, intake or heat source and the right answer flips</span></a></li>'
         '<li><a class="fact" href="#results"><b>77%</b><span>best AI (Gemini 3.5 Flash); open models score 5–12%, guessing scores 14%</span></a></li></ul>')

HERO_CTAS = ('<div class="ctas"><a class="btn primary" href="#build">Build a task now</a>'
             '<button class="btn film" type="button" data-film>▶ Watch the 4-minute film</button></div>')


READ = ('<div class="tm-read"><h2>How to read these scores</h2><p>ThirstMap is the <b>test</b>, not one of the AI models being tested. '
        'We built the landscapes, the water simulation and the answer key; the scores below belong to other companies\' AI models '
        '(Google\'s Gemini, and open models such as Qwen and SmolVLM). A low score means ThirstMap caught that model failing to follow the water, '
        'which is exactly what a good test has to do. The best model reaches 77%, the small open models stay near random guessing (14%), '
        'and even the best one gets both halves of a twin pair right only 6 times in 19.</p></div>')


LEDE = ('<p class="lede big">The data centres that run AI use about 150 billion litres of water a year in India, much of it in '
        'water-stressed Mumbai and Chennai. AI is now being asked to check where that water goes. ThirstMap tests whether it can: '
        'our code generates landscapes, simulates where a data centre\'s cooling water and wastewater flow, and asks AI models to trace it. '
        'The code built the land, so it already knows every answer.</p>')

HERO_FILM = ('<figure class="hero-film"><button type="button" data-film aria-label="Play the 4-minute film">'
             '<img src="film_poster.jpg" alt="" width="1280" height="720"><span class="play">▶</span></button>'
             '<figcaption>The 4-minute film: the problem, how ThirstMap builds and checks every task, and what the AI models got wrong.</figcaption></figure>')


def main(site):
    site = Path(site)
    (site / "_site").mkdir(exist_ok=True)
    for f in ("theme.css", "site.js"):
        shutil.copy(HERE / f, site / "_site" / f)
    shutil.copytree(ROOT / "docs/gifs/walkthrough", site / "gifs", dirs_exist_ok=True)

    # version stamp from the files' content, so browsers never keep an old theme
    ver = hashlib.sha256(b"".join((HERE / f).read_bytes() for f in ("theme.css", "site.js"))).hexdigest()[:10]
    pages = [p for p in site.rglob("*.html") if "_site" not in p.parts]
    for page in pages:
        t = page.read_text(encoding="utf-8")
        if "_site/theme.css" in t:
            continue
        up = "../" * (len(page.relative_to(site).parts) - 1)
        t = t.replace("<html", '<html data-theme="dark"', 1) if 'data-theme=' not in t.split(">", 2)[1] else t
        t = t.replace("</head>", f'{FONTS}<link rel="stylesheet" href="{up}_site/theme.css?v={ver}">'
                                 f'<script src="{up}_site/site.js?v={ver}" defer></script></head>', 1)
        if page.relative_to(site).as_posix() == "index.html":
            a = t.index('<div class="ctas">'); b = t.index("</div>", a) + len("</div>")
            t = t[:a] + HERO_CTAS + t[b:]          # the hero's buttons: build a task first, the film as a pop-up
            a = t.index('<ul class="facts">'); b = t.index("</ul>", a) + len("</ul>")
            t = t[:a] + FACTS + t[b:]              # each number opens the evidence behind it
            t = t.replace("<title>ThirstMap demo</title>", "<title>ThirstMap: AI is drinking India's water. Can it even see where that water goes?</title>", 1)
            t = t.replace("<h1>Can AI trace water through the landscape?</h1>", "<h1>AI is drinking India's water. Can it even see where that water goes?</h1>", 1)
            # say plainly what the crosses mean: they mark the AI models' answers, judged against ThirstMap's key
            t = t.replace("<h3>Scoring</h3><p>Each reply is parsed and compared with the key automatically. Wrong answers are tagged with the trap they fell for. These are the real replies of the four open models to this scene and its twin:</p>",
                          "<h3>Scoring the AI models</h3><p>ThirstMap's answer key is the reference. Each AI model's reply is compared with it automatically: "
                          "<b>✓ means the model was right, ✗ means the model was wrong</b>, tagged with the trap it fell for. Below are the real replies of four small open AI models "
                          "to this scene and its twin. All of them were wrong, which is what the test is built to expose; the best frontier model, Gemini 3.5 Flash, gets 77%.</p>", 1)
            t = t.replace("<h2>Browse the tasks</h2>", "<h2>Browse the tasks</h2><p class=\"lede\">Each task shows ThirstMap's answer and what each AI model replied: "
                          "<b>✓ the model was right</b>, <b>✗ the model was wrong</b>.</p>", 1)
            t = t.replace('<section id="results" class="band"><div class="wrap">\n<h2>Results</h2>', '<section id="results" class="band"><div class="wrap">\n<h2>Results</h2>' + READ, 1)
            a = t.index('<p class="lede big">'); b = t.index("</p>", a) + 4
            t = t[:a] + LEDE + t[b:]
            a = t.index('<figure class="hero-fig">'); b = t.index("</figure>", a) + len("</figure>")
            t = t[:a] + HERO_FILM + t[b:]          # the film on the right; the Gemini pair stays in "Where the models sent the water"
            hero_end = t.index("</header>", t.index('<header class="hero"')) + len("</header>")
            t = t[:hero_end] + BUILD + walkthrough() + t[hero_end:]
        if page.relative_to(site).as_posix() == "leaderboard/index.html":
            t = t.replace('<p class="nav">', READ + '<p class="nav">', 1)
        page.write_text(t, encoding="utf-8")
        print("themed", page.relative_to(site))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site")
