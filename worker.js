/* Web worker: runs Python (Pyodide) with numpy, scipy and the pysa core.
   Keeping the calculations here keeps the page responsive during fits. */
const PYODIDE_VERSION = "314.0.8";
const PYODIDE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
const PY_FILES = [
  "pysa/__init__.py", "pysa/sacfile.py", "pysa/expfile.py", "pysa/model.py",
  "pysa/engine.py", "pysa/optimize.py", "pysa/outputs.py", "pysa/cpp2py.py",
  "webapi.py",
];

let api = null;

async function init(version) {
  try {
    postMessage({ status: "loading_python" });
    importScripts(PYODIDE_URL + "pyodide.js");
    const py = await loadPyodide({ indexURL: PYODIDE_URL });
    postMessage({ status: "loading_scipy" });
    await py.loadPackage(["numpy", "scipy"]);
    postMessage({ status: "loading_pysa" });
    py.FS.mkdirTree("/home/pyodide/sa/pysa");
    const texts = await Promise.all(PY_FILES.map(async (f) => {
      const r = await fetch(`py/${f}?v=${version}`);
      if (!r.ok) throw new Error(`cannot load py/${f} (${r.status})`);
      return r.text();
    }));
    PY_FILES.forEach((f, i) => py.FS.writeFile(`/home/pyodide/sa/${f}`, texts[i]));
    py.runPython(`
import sys
sys.path.insert(0, "/home/pyodide/sa")
import webapi
`);
    api = py.globals.get("webapi").api;
    postMessage({ status: "ready" });
  } catch (err) {
    postMessage({ status: "failed", error: String(err && err.message || err) });
  }
}

onmessage = (e) => {
  const msg = e.data;
  if (msg.init) { init(msg.version || "1"); return; }
  const { id, cmd, payload } = msg;
  if (!api) { postMessage({ id, result: JSON.stringify({ error: "Python is not ready" }) }); return; }
  try {
    const progress = cmd === "fit" ? (s) => postMessage({ id, progress: s }) : undefined;
    const out = api(cmd, JSON.stringify(payload), progress);
    postMessage({ id, result: out });
  } catch (err) {
    postMessage({ id, result: JSON.stringify({ error: String(err && err.message || err) }) });
  }
};
