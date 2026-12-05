/* pysa web — user interface. All calculations run in worker.js (Python/Pyodide). */
"use strict";
const VERSION = "1.0.2";
const NFLAG = 10;
const COLORS = ["#2a6fdb", "#e0533b", "#2e9e5b", "#9b51e0", "#e8a33d", "#1aa3b8",
  "#c2417f", "#6b7a1e", "#8a5a2b", "#555555"];
const STORE_KEY = "pysa-web-state-v1";

// =================================================================== i18n
const I18N = {
  fr: {
    subtitle: "Simulation / Ajustement", files: "Fichiers",
    open_sac: "Ouvrir un fichier de commande (.sac, .sao)…",
    save_sac: "Enregistrer le fichier de commande (.sac)",
    open_exp: "Ouvrir un fichier expérimental (.exp)…", close_exp: "Fermer le fichier expérimental",
    open_model: "Ouvrir un modèle (.py)…", convert_cpp: "Convertir un modèle C++ (.cpp)…",
    examples: "Exemples", ex_demo: "Démo : ajustement (mauvaises valeurs de départ)",
    ex_rs: "Démo : recuit simulé (bornes min/max)", ex_true: "Démo : vraies valeurs (pour simuler)",
    ex_orig: "Fichiers d'origine (modele.sac + modele.cpp)",
    export_sim: "Exporter la simulation (.sim)", export_png: "Exporter le graphique (PNG)",
    reset: "Tout réinitialiser", simulate: "Simuler", fit: "Ajuster", stop: "Stop",
    recuit: "Recuit simulé", tab_setup: "Paramètres", tab_graph: "Graphique", tab_model: "Modèle",
    tab_results: "Résultats", tab_data: "Données exp.", tab_help: "Aide",
    params: "Paramètres du système p[i]", init: "Valeurs initiales ca[k][0]",
    hint_af: "a = ajustable, f = fixe (toucher pour changer). min = max = 0 : pas de bornes.",
    settings: "Intégration et ajustement", flags: "Commutateurs flag[0…9]",
    residuals: "résidus", all_vars: "toutes les variables", apply_model: "Vérifier / appliquer",
    open_py: "Ouvrir .py", save_py: "Enregistrer .py", convert_short: "Convertir .cpp",
    keep_values: "Annuler l'ajustement", max_fev: "Appels max.", anneal_iter: "Itérations recuit",
    seed: "Graine aléatoire", log_params: "optimiser log(p)", log_error: "erreur logarithmique",
    log: "Historique", weights: "Pondération", w_none: "aucune (poids = 1)",
    w_sigma: "σ par variable observée :", w_file: "fichier de poids (.saw)", choose: "Choisir…",
    synthetic: "Fichier expérimental synthétique (simulation + bruit)", noise: "amplitude du bruit",
    relative: "relatif", points: "points", absent: "fraction ABSENT", generate: "Générer",
    exp_data: "Données expérimentales", first_load: "Le premier chargement télécharge Python (≈ 20 Mo) ; ensuite il est en cache.",
    loading_python: "Chargement de Python…", loading_scipy: "Chargement de numpy et scipy…",
    loading_pysa: "Chargement de pysa…", restarting: "Redémarrage de Python…",
    ready: "Prêt", failed: "Impossible de charger Python : ",
    name: "Nom", value: "Valeur", min: "Min", max: "Max",
    x0: "x0", xf: "xf", hout: "hout (pas de sortie)", h0: "h0 (1er pas)", tol: "tol (tol. relative)",
    c_min: "c_min (tol. absolue)", max_step: "pas max.", precision: "Précision", min_f: "Min_f()",
    observed: "Variables observées", indep: "Variable indép.", solver: "Intégrateur",
    command: "Commande", model: "Modèle", exp: "Exp", none: "aucun", points_n: "points",
    values_n: "valeurs", weighted: "pondéré", modified: "modifié",
    sim_done: "Simulation : {n} points, {f} appels de eqdiff, {t} s",
    err_f: "erreur f = {f}, σ = {s} (n = {n})",
    fit_running: "Ajustement en cours ({m})…", fit_done: "Ajustement terminé : f = {f} ({n} appels). {msg}",
    fit_stopped: "Ajustement interrompu : meilleures valeurs conservées (pas d'erreurs-types).",
    no_exp: "Pas de fichier expérimental : ouvrez un .exp ou générez des données synthétiques.",
    no_adj: "Aucune grandeur ajustable : touchez « f » pour la passer en « a ».",
    noise_warn: "flag[{i}] ajoute du bruit ({t}). Continuer quand même ?",
    obs_changed: "Les variables observées ont changé : fichier expérimental fermé.",
    confirm_reset: "Effacer tout le travail en cours et recharger la démo ?",
    confirm_discard: "Le fichier de commande a été modifié. Le remplacer quand même ?",
    model_ok: "Modèle {n} : N_DIFF = {d}, FIRST_VAR = {f}",
    model_err: "Erreur dans le modèle",
    conv_done: "Modèle converti. Vérifiez-le (cherchez TODO).",
    undo_done: "Valeurs d'avant l'ajustement restaurées.",
    syn_done: "Données synthétiques générées : {n} points.",
    calls: "appels", invalid: "Valeur invalide", busy: "Calcul en cours…",
    exp_loaded: "Fichier expérimental lu : {n} points.",
    weights_loaded: "Fichier de poids lu.",
  },
  en: {
    subtitle: "Simulation / Adjustment", files: "Files",
    open_sac: "Open command file (.sac, .sao)…", save_sac: "Save command file (.sac)",
    open_exp: "Open experimental file (.exp)…", close_exp: "Close experimental file",
    open_model: "Open model (.py)…", convert_cpp: "Convert C++ model (.cpp)…",
    examples: "Examples", ex_demo: "Demo: adjustment (wrong starting values)",
    ex_rs: "Demo: simulated annealing (min/max bounds)", ex_true: "Demo: true values (to simulate)",
    ex_orig: "Original files (modele.sac + modele.cpp)",
    export_sim: "Export simulation (.sim)", export_png: "Export graph (PNG)",
    reset: "Reset everything", simulate: "Simulate", fit: "Adjust", stop: "Stop",
    recuit: "Simulated annealing", tab_setup: "Parameters", tab_graph: "Graph", tab_model: "Model",
    tab_results: "Results", tab_data: "Exp. data", tab_help: "Help",
    params: "System parameters p[i]", init: "Initial values ca[k][0]",
    hint_af: "a = adjustable, f = fixed (tap to toggle). min = max = 0: no bounds.",
    settings: "Integration and adjustment", flags: "Switches flag[0…9]",
    residuals: "residuals", all_vars: "all variables", apply_model: "Check / apply",
    open_py: "Open .py", save_py: "Save .py", convert_short: "Convert .cpp",
    keep_values: "Undo adjustment", max_fev: "Max. calls", anneal_iter: "Annealing iterations",
    seed: "Random seed", log_params: "optimise log(p)", log_error: "logarithmic error",
    log: "History", weights: "Weighting", w_none: "none (weights = 1)",
    w_sigma: "σ per observed variable:", w_file: "weight file (.saw)", choose: "Choose…",
    synthetic: "Synthetic experimental file (simulation + noise)", noise: "noise amplitude",
    relative: "relative", points: "points", absent: "ABSENT fraction", generate: "Generate",
    exp_data: "Experimental data", first_load: "The first visit downloads Python (≈ 20 MB); it is cached afterwards.",
    loading_python: "Loading Python…", loading_scipy: "Loading numpy and scipy…",
    loading_pysa: "Loading pysa…", restarting: "Restarting Python…",
    ready: "Ready", failed: "Could not load Python: ",
    name: "Name", value: "Value", min: "Min", max: "Max",
    x0: "x0", xf: "xf", hout: "hout (output step)", h0: "h0 (first step)", tol: "tol (rel. tolerance)",
    c_min: "c_min (abs. tolerance)", max_step: "max. step", precision: "Précision", min_f: "Min_f()",
    observed: "Observed variables", indep: "Independent var.", solver: "Solver",
    command: "Command", model: "Model", exp: "Exp", none: "none", points_n: "points",
    values_n: "values", weighted: "weighted", modified: "modified",
    sim_done: "Simulation: {n} points, {f} calls of eqdiff, {t} s",
    err_f: "error f = {f}, σ = {s} (n = {n})",
    fit_running: "Adjustment running ({m})…", fit_done: "Adjustment finished: f = {f} ({n} calls). {msg}",
    fit_stopped: "Adjustment stopped: best values kept (no standard errors).",
    no_exp: "No experimental file: open an .exp file or generate synthetic data.",
    no_adj: "No adjustable quantity: tap “f” to change it to “a”.",
    noise_warn: "flag[{i}] adds noise ({t}). Continue anyway?",
    obs_changed: "The observed variables changed: experimental file closed.",
    confirm_reset: "Erase all current work and reload the demo?",
    confirm_discard: "The command file was modified. Replace it anyway?",
    model_ok: "Model {n}: N_DIFF = {d}, FIRST_VAR = {f}",
    model_err: "Error in the model",
    conv_done: "Model converted. Check it (search for TODO).",
    undo_done: "Values from before the adjustment restored.",
    syn_done: "Synthetic data generated: {n} points.",
    calls: "calls", invalid: "Invalid value", busy: "Calculating…",
    exp_loaded: "Experimental file read: {n} points.",
    weights_loaded: "Weight file read.",
  },
};
// French versions of the messages written by the Python optimiser
const PY_FR = [
  [/^Initial error\s*:/m, "Erreur initiale :"], [/^Final error\s*:/m, "Erreur finale   :"],
  [/^Function calls:/m, "Appels fonction :"], [/^Stop\s*:/m, "Arrêt           :"],
  [/Standard deviation of residuals \(sigma\)/g, "Écart-type des résidus (sigma)"],
  [/degrees of freedom/g, "degrés de liberté"], [/Adjustable/g, "Ajustable "],
  [/Value/g, "Valeur"], [/Std\. error/g, "Écart-type"], [/Sensitivity/g, "Sensibilité"],
  [/Correlation matrix:/g, "Matrice de corrélation :"],
  [/Calculation stopped because f\(x\[\]\) no longer changes/g, "Calcul interrompu car f(x[]) ne varie plus"],
  [/Calculation stopped because x\[\] no longer changes/g, "Calcul interrompu car x[] ne varie plus"],
  [/Objective reached/g, "Objectif atteint"],
  [/Limited by the maximum number of function calls/g, "Limité par le nombre maximum d'appels"],
  [/Calculation interrupted by the user/g, "Calcul interrompu par l'utilisateur"],
  [/Residual error/g, "Erreur résiduelle"], [/function calls/g, "appels de la fonction"],
  [/Initial error:/g, "Erreur initiale :"], [/experimental points/g, "points expérimentaux"],
  [/adjustables/g, "ajustables"], [/iteration/g, "itération"], [/error =/g, "erreur ="],
  [/Temperature step/g, "Palier de température"], [/calls,/g, "appels,"],
  [/Simulated annealing/g, "Recuit simulé"], [/Optimisation:/g, "Optimisation :"],
  [/Warning: the problem is \(nearly\) singular - some adjustables are not determined by the data or are strongly correlated\./g,
    "Attention : problème (quasi) singulier — certains ajustables ne sont pas déterminés par les données ou sont très corrélés."],
  [/Warning: some a(?:d)?justables are not determined by the data:/g, "Attention : certains ajustables ne sont pas déterminés par les données :"],
  [/: no effect on the observed variables/g, " : aucun effet sur les variables observées"],
  [/ strongly correlated \(r = /g, " fortement corrélés (r = "], [/(\S+) and (\S+) fortement/g, "$1 et $2 fortement"],
  [/only a combination of (.+) is determined/g, "seule une combinaison de $1 est déterminée"],
  [/: relative error > 100 % \(poorly determined\)/g, " : erreur relative > 100 % (mal déterminé)"],
  [/Remedy: fix \(f\) some of them, adjust a combination instead, or add data that separates their effects\./g,
    "Remède : fixer (f) certains d'entre eux, ajuster une combinaison, ou ajouter des données qui séparent leurs effets."],
  [/model, line (\d+) in (\w+)\(\)/g, "modèle, ligne $1 dans $2()"], [/model, line/g, "modèle, ligne"],
  [/Starting values outside their bounds were moved onto the bounds/g, "Valeurs de départ hors bornes ramenées sur les bornes"],
];

let LANG = (() => {
  try { const l = localStorage.getItem("pysa-lang"); if (l) return l; } catch (e) { /* */ }
  return (navigator.language || "fr").toLowerCase().startsWith("fr") ? "fr" : "en";
})();
function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key]) || I18N.en[key] || key;
  if (vars) for (const k in vars) s = s.replace("{" + k + "}", vars[k]);
  return s;
}
function trPy(s) {
  if (LANG !== "fr" || !s) return s;
  for (const [re, fr] of PY_FR) s = s.replace(re, fr);
  return s;
}
function applyI18n() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $("btnLang").textContent = LANG === "fr" ? "EN" : "FR";
  renderHelp();
}

// ================================================================== state
const $ = (id) => document.getElementById(id);
const S = {
  sac: null, sacName: "demo.sac", dirty: false,
  model: "", modelName: "modele.py", modelInfo: null, modelChecked: "",
  exp: null, expName: "",
  weights: { mode: "none", sigma: "", w: null },
  flags: Array(NFLAG).fill(false),
  settings: { solver: "Radau", c_min: "1e-10", max_step: "" },
  tab: "graph",
};
let lastSim = null, lastFit = null, undoValues = null, busy = false, bestTheta = null;

function saveState() {
  try {
    const keep = { ...S };
    localStorage.setItem(STORE_KEY, JSON.stringify(keep));
  } catch (e) { /* storage unavailable or full */ }
}
let saveTimer = null;
function saveSoon() { clearTimeout(saveTimer); saveTimer = setTimeout(saveState, 400); }
function loadState() {
  try {
    const d = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (d && d.sac && d.model) { Object.assign(S, d); return true; }
  } catch (e) { /* */ }
  return false;
}

// ================================================================= worker
let worker = null, readyPromise = null, nextId = 1;
const pending = new Map();
function startWorker(restart) {
  worker = new Worker("worker.js?v=" + VERSION, { type: "module" });
  showLoader(t(restart ? "restarting" : "loading_python"));
  readyPromise = new Promise((resolve, reject) => {
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.status) {
        if (m.status === "ready") { hideLoader(); resolve(); }
        else if (m.status === "failed") { showLoader(t("failed") + m.error, true); reject(new Error(m.error)); }
        else showLoader(t(m.status));
        return;
      }
      const p = pending.get(m.id);
      if (!p) return;
      if (m.progress !== undefined) { if (p.onProgress) p.onProgress(JSON.parse(m.progress)); return; }
      pending.delete(m.id);
      const r = JSON.parse(m.result);
      if (r.error) p.reject(r); else p.resolve(r);
    };
    worker.onerror = (e) => { showLoader(t("failed") + (e.message || "worker error"), true); };
  });
  worker.postMessage({ init: true, version: VERSION, base: new URL("./", location.href).href });
}
async function call(cmd, payload, onProgress) {
  await readyPromise;
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject, onProgress });
    worker.postMessage({ id, cmd, payload });
  });
}
function showLoader(text, error) {
  $("loader").hidden = false;
  $("loaderText").textContent = text;
  $("loader").querySelector(".spinner").style.display = error ? "none" : "";
}
function hideLoader() { $("loader").hidden = true; }

// ================================================================ helpers
function toast(msg, isError, ms) {
  const el = $("toast");
  el.textContent = msg;
  el.className = "toast" + (isError ? " error" : "");
  el.hidden = false;
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.hidden = true; }, ms || (isError ? 7000 : 3500));
}
function status(msg) { $("status").textContent = msg; }
function showError(r, title) {
  const msg = (title ? title + " — " : "") + (r.error || String(r)) + (r.where ? "\n" + trPy(r.where) : "");
  toast(msg, true, 9000);
  status(msg.replace(/\n/g, "  |  "));
  if (r.trace) console.error(r.trace);
  const m = /model, line (\d+)/.exec(r.where || "");
  if (m) markErrorLine(parseInt(m[1], 10));
}
function cleanName(n) { const c = String(n).replace(/_+$/, ""); return c || n; }
function fmt(v) {
  if (v === null || v === undefined || !isFinite(v)) return "";
  if (v === 0) return "0";
  return String(parseFloat(Number(v).toPrecision(6)));
}
function fe(v, d = 4) { return v === null || v === undefined ? "—" : Number(v).toExponential(d); }
function num(s) {
  const v = Number(String(s).trim().replace(",", "."));
  return String(s).trim() !== "" && isFinite(v) ? v : null;
}
function download(name, text, mime) {
  const blob = text instanceof Blob ? text : new Blob([text], { type: mime || "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
function decode(buf) {
  try { return new TextDecoder("utf-8", { fatal: true }).decode(buf); }
  catch (e) { return new TextDecoder("windows-1252").decode(buf); }
}
function pickFile(cb) {
  const inp = $("fileInput");
  inp.value = "";
  inp.onchange = async () => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    cb(decode(await f.arrayBuffer()), f.name);
  };
  inp.click();
}
async function fetchText(path) {
  const r = await fetch(path + "?v=" + VERSION);
  if (!r.ok) throw new Error(path + ": " + r.status);
  return decode(await r.arrayBuffer());
}
function ask(msg) {
  return new Promise((resolve) => {
    const box = $("dialog");
    $("dialogText").textContent = msg;
    $("dlgOk").textContent = "OK";
    $("dlgCancel").textContent = LANG === "fr" ? "Annuler" : "Cancel";
    box.hidden = false;
    const done = (v) => { box.hidden = true; resolve(v); };
    $("dlgOk").onclick = () => done(true);
    $("dlgCancel").onclick = () => done(false);
  });
}
function markDirty() { S.dirty = true; renderFiles(); saveSoon(); }

// ================================================================ payload
function settingsPayload() {
  return {
    solver: S.settings.solver, c_min: num(S.settings.c_min) ?? 1e-10,
    max_step: num(S.settings.max_step), flags: S.flags,
    log_error: $("optLogErr").checked, seed: num($("optSeed").value),
  };
}
function weightsPayload() {
  const w = S.weights;
  if (w.mode === "sigma") return { mode: "sigma", sigma: w.sigma.trim().split(/[\s;,]+/).filter(Boolean).map(Number) };
  if (w.mode === "file" && w.w) return { mode: "file", w: w.w };
  return { mode: "none" };
}
function payload() {
  return { sac: S.sac, model: S.model, exp: S.exp, weights: weightsPayload(), settings: settingsPayload() };
}
function adjustables() {
  const out = [];
  S.sac.params.forEach((e, i) => { if (e.flag === "a") out.push(e); });
  S.sac.init.forEach((e, i) => { if (e.flag === "a") out.push(e); });
  return out;
}

// ============================================================== rendering
function renderFiles() {
  const parts = [];
  parts.push(`${t("command")}: <b>${esc(S.sacName || "—")}</b>${S.dirty ? ` <span class="dirty">(${t("modified")})</span>` : ""}`);
  const mi = S.modelInfo;
  parts.push(`${t("model")}: <b>${esc(S.modelName)}</b>${mi ? ` [${esc(mi.nom_syst)}, N_DIFF=${mi.n_diff}, FIRST_VAR=${mi.first_var}]` : ""}`);
  if (S.exp) {
    const nv = S.exp.y.flat().filter((v) => v !== null).length;
    parts.push(`${t("exp")}: <b>${esc(S.expName)}</b> (${S.exp.x.length} ${t("points_n")}, ${nv} ${t("values_n")})${S.weights.mode !== "none" ? " — " + t("weighted") : ""}`);
  } else parts.push(`${t("exp")}: ${t("none")}`);
  $("files").innerHTML = parts.map((p) => `<span>${p}</span>`).join("");
}
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function renderTable(kind) {
  const list = S.sac[kind];
  const tbl = $(kind === "params" ? "tblParams" : "tblInit");
  let h = `<tr><th></th><th class="c-name">${t("name")}</th><th class="c-val">${t("value")}</th>
    <th class="c-flag">a/f</th><th class="c-min">${t("min")}</th><th class="c-max">${t("max")}</th><th class="c-del"></th></tr>`;
  list.forEach((e, i) => {
    h += `<tr class="${e.flag === "a" ? "adj" : ""}" data-i="${i}">
      <td class="idx">${i}</td>
      <td><input data-f="name" value="${esc(cleanName(e.name))}" autocapitalize="off" autocorrect="off"></td>
      <td><input data-f="value" class="num" value="${fmt(e.value)}" inputmode="decimal"></td>
      <td><button class="flagbtn ${e.flag === "a" ? "on" : ""}" data-f="flag">${e.flag}</button></td>
      <td><input data-f="vmin" class="num" value="${fmt(e.vmin)}" inputmode="decimal"></td>
      <td><input data-f="vmax" class="num" value="${fmt(e.vmax)}" inputmode="decimal"></td>
      <td><button class="delbtn" data-f="del" title="×">×</button></td></tr>`;
  });
  tbl.innerHTML = h;
  tbl.onclick = (ev) => {
    const b = ev.target.closest("button");
    if (!b || busy) return;
    const i = +b.closest("tr").dataset.i;
    if (b.dataset.f === "flag") {
      list[i].flag = list[i].flag === "a" ? "f" : "a";
      renderTable(kind); markDirty();
    } else if (b.dataset.f === "del") {
      ask(`${LANG === "fr" ? "Supprimer" : "Remove"} ${cleanName(list[i].name)} (#${i}) ?`).then((ok) => {
        if (!ok) return;
        list.splice(i, 1);
        if (kind === "init") fixObserved();
        renderTable(kind); markDirty(); renderSettings();
      });
    }
  };
  tbl.oninput = (ev) => {
    const inp = ev.target;
    if (inp.dataset.f && inp.dataset.f !== "name") inp.classList.toggle("bad", num(inp.value) === null);
  };
  tbl.onchange = (ev) => {
    const inp = ev.target;
    const f = inp.dataset.f;
    if (!f) return;
    const i = +inp.closest("tr").dataset.i;
    if (f === "name") {
      const v = inp.value.trim().replace(/\s+/g, "_");
      if (v) list[i].name = v; else inp.value = cleanName(list[i].name);
    } else {
      const v = num(inp.value);
      if (v === null) { inp.classList.add("bad"); toast(t("invalid"), true); return; }
      list[i][f] = v;
      inp.classList.remove("bad");
    }
    markDirty();
  };
}
function fixObserved() {
  S.sac.observed = S.sac.observed.filter((k) => k < S.sac.init.length);
  if (S.exp && S.exp.y[0] && S.exp.y[0].length !== S.sac.observed.length) closeExp(true);
}
function renderTables() { renderTable("params"); renderTable("init"); }

const SETTINGS_FIELDS = [
  ["x0", "sac"], ["xf", "sac"], ["hout", "sac"], ["h0", "sac"], ["tol", "sac"],
  ["c_min", "set"], ["max_step", "set"], ["precision", "sac"], ["min_f", "sac"],
  ["observed", "obs"], ["indep", "indep"], ["solver", "solver"],
];
function renderSettings() {
  const box = $("settings");
  let h = "";
  for (const [k, src] of SETTINGS_FIELDS) {
    let val;
    if (src === "sac") val = fmt(S.sac[k]);
    else if (src === "set") val = S.settings[k];
    else if (src === "obs") val = S.sac.observed.join(" ");
    else if (src === "indep") val = cleanName(S.sac.indep_name);
    if (src === "solver") {
      h += `<label>${t("solver")}</label><select data-k="solver">` +
        ["Radau", "BDF", "LSODA", "RK45", "RK23", "DOP853"].map((s) =>
          `<option ${s === S.settings.solver ? "selected" : ""}>${s}</option>`).join("") + `</select>`;
    } else {
      const im = src === "obs" ? "numeric" : (src === "indep" ? "text" : "decimal");
      h += `<label>${t(k)}</label><input data-k="${k}" data-src="${src}" value="${esc(val)}" inputmode="${im}" autocapitalize="off">`;
    }
  }
  box.innerHTML = h;
  box.onchange = (ev) => {
    const el = ev.target;
    const k = el.dataset.k;
    if (k === "solver") { S.settings.solver = el.value; saveSoon(); return; }
    const src = el.dataset.src;
    if (src === "sac") {
      const v = num(el.value);
      if (v === null) { el.classList.add("bad"); toast(t("invalid"), true); return; }
      S.sac[k] = v;
    } else if (src === "set") {
      if (el.value.trim() !== "" && num(el.value) === null) { el.classList.add("bad"); return; }
      S.settings[k] = el.value.trim();
    } else if (src === "obs") {
      const obs = el.value.trim().split(/[\s,;]+/).filter(Boolean).map(Number);
      if (obs.some((k2) => !Number.isInteger(k2) || k2 < 0 || k2 >= S.sac.init.length)) {
        el.classList.add("bad"); toast(t("invalid"), true); return;
      }
      const changed = obs.join() !== S.sac.observed.join();
      S.sac.observed = obs;
      if (changed && S.exp && S.exp.y[0].length !== obs.length) { closeExp(true); toast(t("obs_changed")); }
      else if (changed && S.exp) S.exp.observed = obs;
    } else if (src === "indep") {
      if (el.value.trim()) S.sac.indep_name = el.value.trim().replace(/\s+/g, "_");
    }
    el.classList.remove("bad");
    markDirty();
  };
}
function renderFlags() {
  const ft = (S.modelInfo && S.modelInfo.flag_text) || Array(NFLAG).fill("");
  let h = "";
  for (let i = 0; i < NFLAG; i++) {
    const on = !!ft[i];
    if (!on) S.flags[i] = false;
    h += `<label class="${on ? "" : "disabled"}" title="${esc(ft[i] || "")}">
      <input type="checkbox" data-i="${i}" ${S.flags[i] ? "checked" : ""} ${on ? "" : "disabled"}> ${i}</label>`;
  }
  $("flags").innerHTML = h;
  $("flags").onchange = (ev) => { S.flags[+ev.target.dataset.i] = ev.target.checked; saveSoon(); };
  $("flagText").textContent = ft.map((s, i) => (s ? `${i} : ${s}` : "")).filter(Boolean).join("\n");
}
function renderModel() {
  $("modelSrc").value = S.model;
  updateLineNos();
  const mi = S.modelInfo;
  $("modelInfo").textContent = mi ? t("model_ok", { n: mi.nom_syst, d: mi.n_diff, f: mi.first_var }) : "";
}
let errLine = 0;
function updateLineNos() {
  const n = $("modelSrc").value.split("\n").length;
  let h = "";
  for (let i = 1; i <= n; i++) h += (i === errLine ? `<span class="err">${i}</span>` : i) + "\n";
  $("lineNos").innerHTML = h;
  $("lineNos").scrollTop = $("modelSrc").scrollTop;
}
function markErrorLine(n) {
  errLine = n;
  updateLineNos();
  const ta = $("modelSrc");
  const lines = ta.value.split("\n");
  const pos = lines.slice(0, n - 1).join("\n").length + (n > 1 ? 1 : 0);
  ta.setSelectionRange(pos, pos + (lines[n - 1] || "").length);
  ta.scrollTop = Math.max(0, (n - 5) * 19.5);
}
function renderExp() {
  const tbl = $("tblExp");
  $("btnSaveExp").disabled = !S.exp;
  if (!S.exp) { tbl.innerHTML = `<tr><td>${t("no_exp")}</td></tr>`; return; }
  let h = `<tr><th>${esc(cleanName(S.sac.indep_name))}</th>` +
    S.sac.observed.map((k) => `<th>${k}: ${esc(cleanName((S.sac.init[k] || {}).name || "?"))}</th>`).join("") + "</tr>";
  S.exp.x.forEach((x, i) => {
    h += `<tr><td>${fmt(x)}</td>` + S.exp.y[i].map((v) => v === null ? `<td class="absent">ABSENT</td>` : `<td>${fmt(v)}</td>`).join("") + "</tr>";
  });
  tbl.innerHTML = h;
  document.querySelectorAll("input[name=wmode]").forEach((r) => { r.checked = r.value === S.weights.mode; });
  $("wSigma").value = S.weights.sigma || "";
}
function renderAll() {
  applyI18n();
  renderFiles(); renderTables(); renderSettings(); renderFlags(); renderModel(); renderExp();
}

// ================================================================== graph
function plotSim(sim, title) {
  if (!window.Plotly || !S.sac) return;
  const sac = S.sac;
  const showAll = $("optAll").checked || !sac.observed.length;
  const vars = showAll ? sac.init.map((_, k) => k) : sac.observed;
  const exp = S.exp;
  const showRes = $("optRes").checked && exp && sim.exp_calc;
  const traces = [];
  for (const k of vars) {
    if (!sim.ca[k]) continue;
    const c = COLORS[k % COLORS.length];
    const name = `${k}: ${cleanName(sac.init[k].name)}`;
    traces.push({ x: sim.x, y: sim.ca[k], mode: "lines", name, line: { color: c, width: 2 }, legendgroup: "v" + k });
    const j = exp ? sac.observed.indexOf(k) : -1;
    if (j >= 0) {
      traces.push({ x: exp.x, y: exp.y.map((r) => r[j]), mode: "markers", name: name + " (exp)",
        marker: { color: "rgba(0,0,0,0)", size: 7, line: { color: c, width: 1.5 } },
        legendgroup: "v" + k, showlegend: false });
      if (showRes) {
        const calc = sim.exp_calc[j];
        traces.push({ x: exp.x, y: exp.y.map((r, i) => (r[j] === null || calc[i] === null ? null : calc[i] - r[j])),
          mode: "markers", marker: { color: c, size: 5 }, yaxis: "y2", legendgroup: "v" + k,
          showlegend: false, name: name + " (res.)" });
      }
    }
  }
  const xlab = cleanName(sac.indep_name);
  const layout = {
    margin: { l: 64, r: 16, t: title ? 36 : 14, b: 46 },
    title: title ? { text: title, font: { size: 14 } } : undefined,
    legend: { orientation: "h", y: 1.02, yanchor: "bottom", x: 0 },
    xaxis: { title: { text: xlab }, type: $("optLogX").checked ? "log" : "linear", anchor: showRes ? "y2" : "y",
      exponentformat: "power", showgrid: true, gridcolor: "#eceff4" },
    yaxis: { domain: showRes ? [0.3, 1] : [0, 1], type: $("optLogY").checked ? "log" : "linear",
      exponentformat: "power", gridcolor: "#eceff4", title: { text: "" } },
    hovermode: "closest", plot_bgcolor: "#fff", paper_bgcolor: "#fff",
  };
  if (showRes) {
    layout.yaxis2 = { domain: [0, 0.22], exponentformat: "power", gridcolor: "#eceff4", zeroline: true,
      zerolinecolor: "#999", title: { text: LANG === "fr" ? "résidus" : "residuals", font: { size: 12 } } };
  }
  Plotly.react("plot", traces, layout, { responsive: true, displaylogo: false,
    modeBarButtonsToRemove: ["lasso2d", "select2d"], toImageButtonOptions: { filename: "pysa", scale: 2 } });
}
function redraw() { if (lastSim) plotSim(lastSim); }

// ================================================================ actions
async function ensureModel() {
  if (S.modelChecked === S.model && S.modelInfo) return true;
  try {
    S.modelInfo = await call("model_info", { model: S.model });
    S.modelChecked = S.model;
    errLine = 0;
    renderModel(); renderFlags(); renderFiles(); saveSoon();
    return true;
  } catch (r) { S.modelInfo = null; renderFiles(); showError(r, t("model_err")); return false; }
}
async function simulate(quiet) {
  if (busy || !S.sac) return;
  if (!(await ensureModel())) return;
  setBusy(true, true);
  try {
    const r = await call("simulate", payload());
    lastSim = r;
    plotSim(r);
    let msg = t("sim_done", { n: r.x.length, f: r.nfev, t: r.elapsed.toFixed(2) });
    if (r.stats) {
      msg += "   |   " + t("err_f", { f: fe(r.stats.f, 5), s: fe(r.stats.sigma), n: r.stats.n });
      if (!lastFit) $("report").textContent = statsText(r.stats);
    }
    if (r.messages && r.messages.length) msg += "   " + r.messages.join(" ");
    status(msg);
    $("statLine").textContent = r.stats ? t("err_f", { f: fe(r.stats.f, 4), s: fe(r.stats.sigma, 3), n: r.stats.n }) : "";
    if (!quiet && isNarrow() && S.tab === "setup") switchTab("graph");
  } catch (r) { showError(r, t("simulate")); }
  setBusy(false);
}
function statsText(st) {
  const fr = LANG === "fr";
  let s = `${fr ? "Erreur résiduelle" : "Residual error"} f = ${fe(st.f, 6)}   n = ${st.n}   ${fr ? "ajustables" : "adjustables"} = ${st.nadj}   sigma = ${fe(st.sigma)}\n\n`;
  s += `${"var".padStart(4)} ${(fr ? "nom" : "name").padEnd(14)}${"n".padStart(5)}${"RMS".padStart(14)}${"max |dev|".padStart(14)}${(fr ? "dév/amp" : "dev/amp").padStart(11)}\n`;
  for (const v of st.per_var) {
    s += `${String(v.var).padStart(4)} ${String(v.name).padEnd(14)}${String(v.n).padStart(5)}${fe(v.rms).padStart(14)}` +
      `${fe(v.max_dev).padStart(14)}${(v.max_dev_rel_amp === null ? "—" : (100 * v.max_dev_rel_amp).toFixed(2) + "%").padStart(11)}\n`;
  }
  return s;
}
function setBusy(b, light) {
  busy = b;
  $("btnSim").disabled = b;
  $("btnFit").disabled = b;
  $("btnStop").hidden = !(b && !light);
  $("setup").style.pointerEvents = b && !light ? "none" : "";
  $("setup").style.opacity = b && !light ? ".6" : "";
  $("modelSrc").readOnly = b && !light;
  if (!b) $("progress").textContent = "";
}
function appendLog(line) {
  const el = $("log");
  el.textContent += trPy(line) + "\n";
  el.scrollTop = el.scrollHeight;
}

async function fit() {
  if (busy || !S.sac) return;
  if (!S.exp) { toast(t("no_exp"), true); return; }
  if (!adjustables().length) { toast(t("no_adj"), true); return; }
  if (!(await ensureModel())) return;
  const ft = S.modelInfo.flag_text;
  for (let i = 0; i < NFLAG; i++) {
    const txt = (ft[i] || "").toLowerCase();
    if (S.flags[i] && (txt.includes("bruit") || txt.includes("noise")) && !(await ask(t("noise_warn", { i, t: ft[i] })))) return;
  }
  const method = $("method").value;
  undoValues = { p: S.sac.params.map((e) => e.value), c: S.sac.init.map((e) => e.value) };
  const snapshot = JSON.parse(JSON.stringify(S.sac));
  bestTheta = null;
  $("log").textContent = "";
  $("report").textContent = "";
  setBusy(true);
  status(t("fit_running", { m: $("method").selectedOptions[0].textContent }));
  if (isNarrow() && S.tab === "setup") switchTab("graph");
  const opts = { method, max_fev: num($("optMaxFev").value) || 20000, log_params: $("optLogP").checked,
    anneal_maxiter: num($("optAnneal").value) || 200, seed: num($("optSeed").value) };
  fitSnapshot = snapshot;
  try {
    const r = await call("fit", { ...payload(), options: opts }, (m) => {
      $("progress").textContent = `${m.nfev} ${t("calls")}   f = ${fe(m.f, 5)}`;
      if (m.line) appendLog(m.line);
      if (m.theta) bestTheta = m.theta;
      if (m.sim) plotSim(m.sim, LANG === "fr" ? "ajustement en cours…" : "adjustment in progress…");
    });
    lastFit = r;
    lastSim = r;
    // copy back the values (keep the user's names and flags)
    r.sac.params.forEach((e, i) => { if (S.sac.params[i]) S.sac.params[i].value = e.value; });
    r.sac.init.forEach((e, i) => { if (S.sac.init[i]) S.sac.init[i].value = e.value; });
    renderTables();
    markDirty();
    $("report").textContent = trPy(r.report) + "\n\n" + "-".repeat(78) + "\n" + statsText(r.stats);
    ["dlSao", "dlSar", "dlSad", "btnUseSao"].forEach((id) => { $(id).disabled = false; });
    plotSim(r);
    $("statLine").textContent = t("err_f", { f: fe(r.stats.f, 4), s: fe(r.stats.sigma, 3), n: r.stats.n });
    status(t("fit_done", { f: fe(r.f, 5), n: r.nfev, msg: trPy(r.message) }));
    toast(t("fit_done", { f: fe(r.f, 4), n: r.nfev, msg: "" }));
  } catch (r) {
    if (!(r && r.stopped)) showError(r, t("fit"));
  }
  setBusy(false);
}
let fitSnapshot = null;
function stopFit() {
  if (!busy) return;
  worker.terminate();
  for (const [, p] of pending) p.reject({ stopped: true });
  pending.clear();
  // keep the best values found so far
  if (bestTheta && fitSnapshot) {
    const adj = [];
    fitSnapshot.params.forEach((e, i) => { if (e.flag === "a") adj.push(["params", i]); });
    fitSnapshot.init.forEach((e, i) => { if (e.flag === "a") adj.push(["init", i]); });
    adj.forEach(([k, i], j) => { if (S.sac[k][i] && bestTheta[j] !== null) S.sac[k][i].value = bestTheta[j]; });
    renderTables(); markDirty();
    $("btnUseSao").disabled = false;
  }
  appendLog(t("fit_stopped"));
  status(t("fit_stopped"));
  setBusy(false);
  startWorker(true);
  readyPromise.then(() => { S.modelChecked = ""; simulate(true); });
}
function undoFit() {
  if (!undoValues) return;
  undoValues.p.forEach((v, i) => { if (S.sac.params[i]) S.sac.params[i].value = v; });
  undoValues.c.forEach((v, i) => { if (S.sac.init[i]) S.sac.init[i].value = v; });
  renderTables(); markDirty(); toast(t("undo_done")); simulate(true);
}

// ------------------------------------------------------------------ files
async function loadSacText(text, name) {
  try {
    const r = await call("parse_sac", { text });
    S.sac = r.sac; S.sacName = name; S.dirty = false;
    lastFit = null; undoValues = null;
    ["dlSao", "dlSar", "dlSad", "btnUseSao"].forEach((id) => { $(id).disabled = true; });
    if (S.exp && S.exp.y[0] && S.exp.y[0].length !== S.sac.observed.length) closeExp(true);
    renderAll(); saveSoon();
    return true;
  } catch (r) { showError(r, t("open_sac")); return false; }
}
async function loadExpText(text, name) {
  try {
    const r = await call("parse_exp", { text, observed: S.sac.observed });
    S.exp = r.exp; S.expName = name;
    if (S.weights.mode === "file") S.weights = { mode: "none", sigma: S.weights.sigma, w: null };
    renderExp(); renderFiles(); saveSoon();
    toast(t("exp_loaded", { n: S.exp.x.length }));
    return true;
  } catch (r) { showError(r, t("open_exp")); return false; }
}
function closeExp(silent) {
  S.exp = null; S.expName = "";
  S.weights = { mode: "none", sigma: S.weights.sigma, w: null };
  renderExp(); renderFiles(); saveSoon();
  if (!silent) simulate(true);
}
function setModel(src, name) {
  S.model = src; S.modelName = name; S.modelChecked = ""; S.modelInfo = null; errLine = 0;
  renderModel(); renderFiles(); saveSoon();
}
async function loadExample(sacFile, expFile, cppFile) {
  if (S.dirty && !(await ask(t("confirm_discard")))) return;
  try {
    const [sacT, modelT, expT] = await Promise.all([fetchText("examples/" + sacFile),
      fetchText("examples/modele.py"), expFile ? fetchText("examples/" + expFile) : null]);
    setModel(modelT, "modele.py");
    S.exp = null; S.expName = "";
    await loadSacText(sacT, sacFile);
    if (expT) await loadExpText(expT, expFile); else closeExp(true);
    if (cppFile) toast(LANG === "fr" ? "modele.py est la traduction Python de modele.cpp (onglet Modèle)." :
      "modele.py is the Python translation of modele.cpp (Model tab).");
    await ensureModel();
    simulate(true);
  } catch (e) { showError(e.error ? e : { error: String(e) }); }
}

async function menuAction(act) {
  $("fileMenu").hidden = true;
  if (busy && !["exportSim", "exportPng"].includes(act)) { toast(t("busy")); return; }
  switch (act) {
    case "openSac":
      if (S.dirty && !(await ask(t("confirm_discard")))) return;
      pickFile(async (txt, name) => { if (await loadSacText(txt, name)) simulate(true); });
      break;
    case "saveSac":
      call("sac_text", { sac: S.sac }).then((r) => {
        download(S.sacName.replace(/\.sao$/i, ".sac") || "modele.sac", r.text);
        S.dirty = false; renderFiles(); saveSoon();
      }).catch((r) => showError(r));
      break;
    case "openExp":
      pickFile(async (txt, name) => { if (await loadExpText(txt, name)) simulate(true); });
      break;
    case "closeExp": closeExp(); break;
    case "openModel":
      pickFile(async (txt, name) => { setModel(txt, name); if (await ensureModel()) simulate(true); });
      break;
    case "convertCpp":
      pickFile(async (txt, name) => {
        try {
          const r = await call("convert", { text: txt });
          setModel(r.py, name.replace(/\.cpp$/i, "") + ".py");
          switchTab("model");
          toast(t("conv_done") + (r.warnings.length ? "\n" + r.warnings.slice(0, 5).join("\n") : ""), false, 8000);
          await ensureModel();
        } catch (r) { showError(r, t("convert_cpp")); }
      });
      break;
    case "exDemo": loadExample("demo.sac", "demo.exp"); break;
    case "exRS": loadExample("demoRS.sac", "demo.exp").then(() => { $("method").value = "recuit"; $("optLogP").checked = true; }); break;
    case "exTrue": loadExample("demo_true.sac", null); break;
    case "exOrig": loadExample("modele.sac", null, "modele.cpp"); break;
    case "exportSim": {
      if (!lastSim) return;
      const head = [cleanName(S.sac.indep_name)].concat(S.sac.init.map((e) => cleanName(e.name)));
      let s = head.join("\t") + "\r\n";
      lastSim.x.forEach((x, i) => { s += [x].concat(lastSim.ca.map((r) => r[i])).map((v) => v === null ? "" : Number(v).toExponential(6)).join("\t") + "\r\n"; });
      download(S.sacName.replace(/\.\w+$/, "") + ".sim", s);
      break;
    }
    case "exportPng":
      if (window.Plotly) Plotly.downloadImage("plot", { format: "png", filename: "pysa", scale: 2, width: 1100, height: 750 });
      break;
    case "reset":
      if (!(await ask(t("confirm_reset")))) return;
      try { localStorage.removeItem(STORE_KEY); } catch (e) { /* */ }
      S.dirty = false;
      loadExample("demo.sac", "demo.exp");
      break;
  }
}

// ==================================================================== tabs
function isNarrow() { return window.matchMedia("(max-width: 1000px)").matches; }
function switchTab(tab) {
  if (!isNarrow() && tab === "setup") tab = "graph";
  S.tab = tab;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  const narrow = isNarrow();
  $("setup").classList.toggle("hidden-narrow", narrow && tab !== "setup");
  document.querySelector(".right").classList.toggle("hidden-narrow", narrow && tab === "setup");
  ["graph", "model", "results", "data", "help"].forEach((id) => { $(id).hidden = id !== tab && !(tab === "setup" && id === "graph"); });
  if (tab === "graph" && window.Plotly && $("plot").data) setTimeout(() => Plotly.Plots.resize("plot"), 30);
  if (tab === "model") updateLineNos();
}

// ==================================================================== help
function renderHelp() {
  const fr = LANG === "fr";
  $("helpText").innerHTML = fr ? `
<h2>pysa — mode d'emploi</h2>
<p>Version web du programme <b>Sa</b>. Tous les calculs se font dans votre navigateur (Python + scipy) : rien n'est envoyé sur un serveur, et votre travail est conservé sur cet appareil.</p>
<h3>Démarrer</h3>
<ol><li>Menu <b>☰ Fichiers</b> : ouvrez un fichier de commande <code>.sac</code>, un modèle <code>.py</code> et éventuellement un fichier expérimental <code>.exp</code> — ou chargez un exemple.</li>
<li><b>▶ Simuler</b> calcule les courbes avec les valeurs actuelles.</li>
<li>Passez en <b>a</b> (ajustable) les paramètres à déterminer, choisissez une méthode, puis <b>⚙ Ajuster</b>. Le bouton <b>■ Stop</b> interrompt le calcul en gardant les meilleures valeurs.</li>
<li>Onglet <b>Résultats</b> : valeurs, écarts-types, matrice de corrélation, et téléchargement des fichiers <code>.sao</code> (valeurs optimisées), <code>.sar</code> (historique), <code>.sad</code> (calc/exp). Pensez à <b>Enregistrer le fichier de commande</b>.</li></ol>
<h3>Fichiers</h3>
<p><code>.sac</code> : lignes <code>nom valeur a|f min max</code> ; min = max = 0 : pas de bornes. <code>.exp</code> : colonne 1 = temps, puis une colonne par variable observée (ordre de <i>Variables observées</i>) ; une donnée manquante s'écrit <code>ABSENT</code>.</p>
<h3>Méthodes</h3>
<p><b>Levenberg-Marquardt</b> : en général la plus rapide. <b>Rosenbrock</b> : la méthode du Sa d'origine. <b>Powell</b>, <b>Simplex</b> : sans dérivées. <b>Recuit simulé</b> : recherche globale, exige des bornes min &lt; max pour chaque ajustable. Le calcul s'arrête quand f &lt; <b>Min_f()</b> (mettre 0 pour converger complètement) ou quand f ne varie plus (<b>Précision</b>). <b>optimiser log(p)</b> aide quand les paramètres couvrent plusieurs ordres de grandeur.</p>
<h3>Écrire un modèle (onglet Modèle)</h3>
<pre>N_DIFF = 3          # nombre d'équations différentielles
FIRST_VAR = 0       # 1re variable intégrée
FLAG_TEXT = {0: "ON : paramètres tous positifs"}

def eqdiff(x, y, p):          # A -> B -> C
    r0 = p[0]*y[0]
    r1 = p[1]*y[1]
    return [-r0, r0 - r1, r1]

def fappel(s):                # facultatif
    if s.flag[0]:
        s.p[:] = fabs(s.p)
    s.integrate()
    s.ca[3] = s.p[2]*s.ca[1]   # post-calcul (absorbance…)</pre>
<p>Dans <code>fappel</code>, <code>s</code> donne accès à <code>s.p</code>, <code>s.ca[k][i]</code>, <code>s.ind[i]</code>, <code>s.flag[i]</code>, <code>s.integrate()</code>, <code>s.bruit(k, d)</code>. Les erreurs de syntaxe sont signalées avec leur numéro de ligne. Les modèles C++ (<code>.cpp</code>) de Sa peuvent être convertis automatiquement.</p>
<h3>Hors ligne / tablette</h3>
<p>Après un premier chargement, Python est en cache. Sur Android : menu ⋮ de Chrome → « Ajouter à l'écran d'accueil ».</p>
<p class="hint">pysa web ${VERSION}</p>` : `
<h2>pysa — how to use</h2>
<p>Web version of the <b>Sa</b> program. All calculations run in your browser (Python + scipy): nothing is sent to a server, and your work is kept on this device.</p>
<h3>Getting started</h3>
<ol><li><b>☰ Files</b> menu: open a command file <code>.sac</code>, a model <code>.py</code> and optionally an experimental file <code>.exp</code> — or load an example.</li>
<li><b>▶ Simulate</b> draws the curves for the current values.</li>
<li>Set the parameters to determine to <b>a</b> (adjustable), choose a method, then <b>⚙ Adjust</b>. <b>■ Stop</b> interrupts and keeps the best values.</li>
<li><b>Results</b> tab: values, standard errors, correlation matrix, and downloads of <code>.sao</code> (optimised values), <code>.sar</code> (history), <code>.sad</code> (calc/exp). Remember to <b>Save the command file</b>.</li></ol>
<h3>Files</h3>
<p><code>.sac</code>: lines <code>name value a|f min max</code>; min = max = 0: no bounds. <code>.exp</code>: column 1 = time, then one column per observed variable (order of <i>Observed variables</i>); a missing value is written <code>ABSENT</code>.</p>
<h3>Methods</h3>
<p><b>Levenberg-Marquardt</b>: usually the fastest. <b>Rosenbrock</b>: the original Sa method. <b>Powell</b>, <b>Simplex</b>: derivative-free. <b>Simulated annealing</b>: global search, needs min &lt; max for each adjustable. The calculation stops when f &lt; <b>Min_f()</b> (set 0 for full convergence) or when f no longer changes (<b>Précision</b>). <b>optimise log(p)</b> helps when parameters span several orders of magnitude.</p>
<h3>Writing a model (Model tab)</h3>
<pre>N_DIFF = 3          # number of differential equations
FIRST_VAR = 0       # first integrated variable
FLAG_TEXT = {0: "ON : all parameters positive"}

def eqdiff(x, y, p):          # A -> B -> C
    r0 = p[0]*y[0]
    r1 = p[1]*y[1]
    return [-r0, r0 - r1, r1]

def fappel(s):                # optional
    if s.flag[0]:
        s.p[:] = fabs(s.p)
    s.integrate()
    s.ca[3] = s.p[2]*s.ca[1]   # post-calculation (absorbance…)</pre>
<p>In <code>fappel</code>, <code>s</code> gives <code>s.p</code>, <code>s.ca[k][i]</code>, <code>s.ind[i]</code>, <code>s.flag[i]</code>, <code>s.integrate()</code>, <code>s.bruit(k, d)</code>. Errors are reported with their line number. Sa C++ models (<code>.cpp</code>) can be converted automatically.</p>
<h3>Offline / tablets</h3>
<p>After the first visit Python is cached. On Android: Chrome ⋮ menu → “Add to Home screen”.</p>
<p class="hint">pysa web ${VERSION}</p>`;
}

// ================================================================== wiring
function wire() {
  $("btnFile").onclick = (e) => { e.stopPropagation(); $("fileMenu").hidden = !$("fileMenu").hidden; };
  document.addEventListener("click", (e) => { if (!e.target.closest(".menu-wrap")) $("fileMenu").hidden = true; });
  document.querySelectorAll("[data-act]").forEach((b) => { b.onclick = () => menuAction(b.dataset.act); });
  $("btnSim").onclick = () => simulate();
  $("btnFit").onclick = fit;
  $("btnStop").onclick = stopFit;
  $("btnLang").onclick = () => {
    LANG = LANG === "fr" ? "en" : "fr";
    try { localStorage.setItem("pysa-lang", LANG); } catch (e) { /* */ }
    renderAll(); redraw();
  };
  document.querySelectorAll(".tab").forEach((b) => { b.onclick = () => switchTab(b.dataset.tab); });
  window.addEventListener("resize", () => switchTab(S.tab));
  ["optRes", "optLogX", "optLogY", "optAll"].forEach((id) => { $(id).onchange = redraw; });
  document.querySelectorAll("[data-add]").forEach((b) => {
    b.onclick = () => {
      if (busy) return;
      const list = S.sac[b.dataset.add];
      list.push({ name: (b.dataset.add === "params" ? "p" : "var") + list.length, value: 0, flag: "f", vmin: 0, vmax: 0 });
      renderTables(); renderSettings(); markDirty();
    };
  });
  // model editor
  const ta = $("modelSrc");
  ta.addEventListener("input", () => { S.model = ta.value; errLine = 0; updateLineNos(); saveSoon(); });
  ta.addEventListener("scroll", () => { $("lineNos").scrollTop = ta.scrollTop; });
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const s = ta.selectionStart;
      ta.setRangeText("    ", s, ta.selectionEnd, "end");
      ta.dispatchEvent(new Event("input"));
    }
  });
  $("btnApplyModel").onclick = async () => { S.modelChecked = ""; if (await ensureModel()) { toast($("modelInfo").textContent); simulate(true); } };
  $("btnSaveModel").onclick = () => download(S.modelName || "modele.py", S.model, "text/x-python;charset=utf-8");
  // results
  const base = () => S.sacName.replace(/\.\w+$/, "");
  $("dlSao").onclick = () => lastFit && download(base() + ".sao", lastFit.sao);
  $("dlSar").onclick = () => lastFit && download(base() + ".sar", lastFit.sar);
  $("dlSad").onclick = () => (lastFit || lastSim) && download(base() + ".sad", (lastFit || lastSim).sad || "");
  $("btnUseSao").onclick = undoFit;
  // data tab
  document.querySelectorAll("input[name=wmode]").forEach((r) => {
    r.onchange = () => {
      if (r.value === "file" && !S.weights.w) { $("btnWeights").click(); return; }
      S.weights.mode = r.value; renderFiles(); saveSoon();
    };
  });
  $("wSigma").onchange = () => { S.weights.sigma = $("wSigma").value; S.weights.mode = "sigma"; renderExp(); renderFiles(); saveSoon(); };
  $("btnWeights").onclick = () => {
    if (!S.exp) { toast(t("no_exp"), true); renderExp(); return; }
    pickFile(async (txt) => {
      try {
        const r = await call("parse_weights", { text: txt, npt: S.exp.x.length, nobs: S.sac.observed.length });
        S.weights = { mode: "file", sigma: S.weights.sigma, w: r.w };
        renderExp(); renderFiles(); saveSoon(); toast(t("weights_loaded"));
      } catch (r) { showError(r); renderExp(); }
    });
  };
  $("btnSyn").onclick = async () => {
    if (busy) return;
    if (!(await ensureModel())) return;
    try {
      const r = await call("synthetic", { ...payload(), sigma: num($("synSigma").value) || 0,
        relative: $("synRel").checked, points: num($("synN").value), absent: num($("synAbs").value) || 0,
        seed: num($("optSeed").value) });
      const name = S.sacName.replace(/\.\w+$/, "") + "_synth.exp";
      if (await loadExpText(r.text, name)) {
        toast(t("syn_done", { n: S.exp.x.length }));
        simulate(true);
      }
    } catch (r) { showError(r); }
  };
  $("btnSaveExp").onclick = () => {
    if (!S.exp) return;
    let s = "";
    S.exp.x.forEach((x, i) => { s += [Number(x).toExponential(6)].concat(S.exp.y[i].map((v) => v === null ? "ABSENT" : Number(v).toExponential(6))).join("\t") + "\r\n"; });
    download(S.expName || "data.exp", s);
  };
  // keyboard shortcuts (desktop)
  document.addEventListener("keydown", (e) => {
    if (e.key === "F9") { e.preventDefault(); simulate(); }
    else if (e.key === "F10") { e.preventDefault(); fit(); }
    else if (e.key === "Escape" && busy) stopFit();
  });
  window.addEventListener("beforeunload", saveState);
}

// =================================================================== start
async function start() {
  wire();
  const restored = loadState();
  applyI18n();
  if (restored) renderAll();
  switchTab(S.tab || "graph");
  startWorker(false);
  try { await readyPromise; } catch (e) { return; }
  $("btnSim").disabled = false;
  $("btnFit").disabled = false;
  if (restored) {
    S.modelChecked = "";
    if (await ensureModel()) simulate(true);
  } else {
    await loadExample("demo.sac", "demo.exp");
  }
  status(t("ready"));
}
start();
