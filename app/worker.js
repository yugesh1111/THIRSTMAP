// Runs the real ThirstMap Python package in Pyodide, off the page's main thread.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.28.0/full/";
importScripts(PYODIDE + "pyodide.js");

let ready = null;

async function boot() {
  postMessage(JSON.stringify({ progress: "boot", detail: "starting Python in your browser" }));
  const py = await loadPyodide({ indexURL: PYODIDE });
  postMessage(JSON.stringify({ progress: "boot", detail: "loading numpy, Pillow and matplotlib" }));
  await py.loadPackage(["numpy", "pillow", "matplotlib"]);
  postMessage(JSON.stringify({ progress: "boot", detail: "loading the ThirstMap code from the repository" }));
  const files = await (await fetch("py/manifest.json")).json();
  for (const f of files) {
    const text = await (await fetch("py/" + f)).text();
    const path = "/home/pyodide/tm/" + f;
    py.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    py.FS.writeFile(path, text);
  }
  py.runPython("import sys, os; os.environ['MPLBACKEND']='Agg'; sys.path.insert(0, '/home/pyodide/tm')");
  postMessage(JSON.stringify({ progress: "boot", detail: "warming up matplotlib (first run only)" }));
  py.runPython("import live");
  postMessage(JSON.stringify({ progress: "ready", detail: String(files.length) }));
  return py;
}

onmessage = async (e) => {
  const { id, cmd, args } = e.data;
  try {
    if (!ready) ready = boot();
    const py = await ready;
    if (cmd === "boot") { postMessage(JSON.stringify({ id, result: "{}" })); return; }
    const run = py.globals.get("live").run;
    const result = run(cmd, JSON.stringify(args || {}));
    postMessage(JSON.stringify({ id, result }));
  } catch (err) {
    postMessage(JSON.stringify({ id, result: JSON.stringify({ error: String(err) }) }));
  }
};
