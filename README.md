# pysa web — Simulation / Ajustement in the browser

Web version of pysa. The whole program (Python, numpy, scipy and the pysa code)
runs **in the visitor's browser** through [Pyodide](https://pyodide.org), so there's
no server to run. It works on Android tablets, iPads, Chromebooks and computers.

## Publish on GitHub Pages (about 5 minutes)

1. Sign in to GitHub and create a new repository, for example `pysa`. Make it
   **Public**: GitHub Pages is free for public repositories.
2. On the repository page, click **Add file ▸ Upload files**. Drag in **the
   contents** of this folder: `index.html`, `app.js`, `worker.js`, `style.css`,
   `manifest.webmanifest`, `icon.svg`, `.nojekyll`, and the `py/` and `examples/`
   folders. Then click **Commit changes**.
   * `.nojekyll` is required. Without it GitHub drops `__init__.py`. If your
     computer hides files starting with a dot, create the file on GitHub with
     **Add file ▸ Create new file**, name it `.nojekyll` and leave it empty.
3. Go to **Settings ▸ Pages**. Under *Build and deployment* choose
   **Source: Deploy from a branch**, **Branch: main**, folder **/ (root)**, then click **Save**.
4. After a minute or two the site is online at
   `https://<your-github-name>.github.io/pysa/`. Give that link to your students.

To update the site later, upload the changed files again.

**Version number:** whenever you change a `.py` file in `py/`, also increase
`VERSION` at the top of `app.js` (e.g. `"1.0.1"`). This forces browsers to load
the new files instead of their cached copies.

## Trying it on your own computer first

Opening `index.html` by double-click won't work, because browsers block web workers
on `file://` pages. Serve the folder instead:

```
cd pysa-web
python -m http.server 8000
```
Then open http://localhost:8000.

## What students need to know

* The first visit downloads Python, about 20 MB. After that it's cached and starts
  in a few seconds.
* Their work (command file, model, data) is saved automatically in that browser on
  that device. To keep or hand in a file, use **☰ Fichiers ▸ Enregistrer…** and the
  download buttons in the *Résultats* tab.
* On Android: Chrome menu ⋮ ▸ **Add to Home screen** gives an app-like icon.
* No data leaves the device: models and data aren't sent anywhere.
* The interface switches between French and English with the FR/EN button.

## Folder contents

| Path | Role |
|---|---|
| `index.html`, `style.css`, `app.js` | the interface |
| `worker.js` | starts Python in the background, so the page stays responsive |
| `py/pysa/` | the pysa calculation code, identical to the desktop version |
| `py/webapi.py` | the link between the page and pysa |
| `examples/` | demo files loaded from the ☰ menu |

Pyodide is loaded from `cdn.jsdelivr.net`, and the graphs use Plotly from the same
CDN. Both are free public CDNs.
