/* MUSEUM 360 – browser interface.
 * The page holds no data logic: it asks the Python server for the state
 * (read from the data structures) and sends one action per button.
 */
"use strict";

const ICON = {
  dashboard: "\u{13250}", artifacts: "\u{131A3}", galleries: "\u{13257}", visitors: "\u{130BB}",
  restoration: "\u{13338}", storage: "\u{1326F}", time_capsule: "\u{132F9}", history: "\u{133DE}",
  eye: "\u{13080}", hieroglyph: "\u{13080}", djed: "\u{132BD}",
};

const PAGES = [
  ["dashboard", "Dashboard", "header_banner.jpg", "MUSEUM 360", "Preserving our history… for future generations"],
  ["artifacts", "Artifacts", "header_artifacts.jpg", "Artifacts", "The whole collection · Linked List"],
  ["galleries", "Galleries & Exhibitions", "header_galleries.jpg", "Galleries & Exhibitions", "Halls in an Array · showcases in a 2D Array"],
  ["visitors", "Visitors", "header_visitors.jpg", "Visitors", "Entry line · Queue (first come, first served)"],
  ["restoration", "Restoration", "header_restoration.jpg", "Restoration", "Requests handled in order · Queue"],
  ["storage", "Storage", "header_storage.jpg", "Storage", "Shelves · fixed-size Array"],
  ["time_capsule", "Time Capsule", "header_timecapsule.jpg", "Time Capsule", "Stories kept for future generations · Linked List"],
  ["history", "Activity History", "header_history.jpg", "Activity History", "Every action on a Stack · Undo the last one"],
  ["hieroglyph", "Hieroglyph AI", "art_papyrus.jpg", "Hieroglyph AI", "Experimental · Discover · Decode · Understand"],
];

const CATEGORIES = ["Statue", "Funerary", "Jewelry", "Manuscript", "Stela", "Pottery", "Tool", "Mask"];
const TICKETS = ["Adult", "Student", "Child", "Foreign Visitor"];
const PHOTOS = ["art_canopic_jar.jpg", "art_necklace.jpg", "art_papyrus.jpg", "art_sarcophagus.jpg",
  "art_scarab.jpg", "art_scribe.jpg", "art_stela.jpg", "art_ushabti.jpg", "art_ushabti_2.jpg", "bastet_statue.png"];

const S = {
  state: null, page: "dashboard",
  sel: { artifact: null, hall: null, story: null, active: null },
  q: { artifacts: "", stories: "" }, hits: { artifacts: null, stories: null },
};

/* ---------------- helpers ---------------- */
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const img = (name) => (name ? `/assets/images/${encodeURIComponent(name)}` : "");
const g = (key) => `<span class="g">${ICON[key]}</span>`;
const time = (stamp) => (stamp || "").slice(11);

function fmtDate(stamp) {
  const d = new Date((stamp || "").replace(" ", "T"));
  if (isNaN(d)) return esc(stamp);
  return d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" }) +
    " · " + d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
}
function card(title, glyph, body, right = "") {
  return `<div class="card"><div class="card-head">${g(glyph)}<span class="card-title">${esc(title)}</span>
    <span class="spacer"></span>${right}</div>${body}</div>`;
}
function table(headers, rows, opts = {}) {
  if (!rows.length) return `<div class="table-wrap"><div class="empty">${opts.empty || "Nothing here yet."}</div></div>`;
  const head = headers.map((h) => `<th>${h}</th>`).join("");
  const body = rows.map((r) => `<tr ${r.attrs || ""}>${r.cells.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
  return `<div class="table-wrap" style="${opts.style || ""}"><table class="data"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}
const artifact = (id) => S.state.artifacts.find((a) => a.id === id);
const hall = (i) => S.state.galleries.halls.find((h) => h.index === i);

/* ---------------- server calls ---------------- */
async function load() {
  try {
    const r = await fetch("/api/state");
    if (!r.ok) throw new Error("Could not load state");
    S.state = await r.json();
    render();
    if (S.page === "hieroglyph") hgStatus();
  } catch {
    $("content").innerHTML = '<div class="card" role="alert">Could not load museum data. Check the server console. <button class="btn" onclick="App.reload()">Retry</button></div>';
  }
}
let actionBusy = false;
async function act(op, args = {}, quiet = false) {
  if (actionBusy) return { ok: false, error: "Please wait for the current action." };
  actionBusy = true;
  document.body.setAttribute("aria-busy", "true");
  try {
    const r = await fetch("/api/action", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ op, args }),
    });
    const res = await r.json();
    if (res.state) S.state = res.state;
    if (!r.ok || !res.ok) {
      if (!quiet) toast(res.error || "Action failed.", true);
      return { ...res, ok: false };
    }
    try { await refreshSearch(); } catch { S.hits = { artifacts: null, stories: null }; }
    toast(res.message);
    render();
    return res;
  } catch {
    const error = "Connection lost. Check the server and reload before retrying.";
    if (!quiet) toast(error, true);
    return { ok: false, error };
  } finally {
    actionBusy = false;
    document.body.removeAttribute("aria-busy");
  }
}
async function refreshSearch() {
  for (const kind of ["artifacts", "stories"]) {
    const q = S.q[kind].trim();
    if (!q) { S.hits[kind] = null; continue; }
    const r = await fetch(`/api/search?kind=${kind}&q=${encodeURIComponent(q)}`);
    if (!r.ok) throw new Error("Search failed");
    const data = await r.json();
    if (S.q[kind].trim() === q) S.hits[kind] = data.ids;
  }
}
let searchTimer = null;
function onSearch(kind, value) {
  S.q[kind] = value;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    try {
      await refreshSearch();
      if (S.q[kind] !== value || S.page !== (kind === "stories" ? "time_capsule" : "artifacts")) return;
      const id = kind === "stories" ? "q-story" : "q-art";
      const input = $(id), focused = document.activeElement === input;
      const start = input?.selectionStart, end = input?.selectionEnd;
      renderPage();
      if (focused) { $(id).focus(); $(id).setSelectionRange(start, end); }
    } catch { toast("Search failed. Check the connection and try again.", true); }
  }, 180);
}

/* ---------------- Hieroglyph AI ---------------- */
S.hg = { file: null, url: "", result: null, busy: false, error: "", status: null,
  checking: false, layout: "rows", direction: "rtl", enhancement: "none", pick: null };

async function hgStatus() {
  const h = S.hg;
  if (h.checking) return;
  h.checking = true;
  try {
    const res = await fetch("/api/hieroglyph/status");
    if (!res.ok) throw new Error("Status unavailable");
    h.status = await res.json();
  } catch { h.status = { ready: false, errors: ["Could not check AI status. Check the local server."], warnings: [] }; }
  finally { h.checking = false; if (S.page === "hieroglyph") renderPage(); }
}
function hgSelect(name, label, options) {
  return `<label>${label} <select class="hg-select" ${S.hg.busy ? "disabled" : ""} onchange="App.hgSet('${name}', this.value)">${options.map(([v, t]) =>
    `<option value="${v}" ${S.hg[name] === v ? "selected" : ""}>${t}</option>`).join("")}</select></label>`;
}
// Typeset study plates drawn from training records. Never pass the key to YOLO.
const studies = [
  ["Hekenu oil", "V28-V31-W24-G43", "Sandstone"],
  ["A wish for life", "D2-Z1-V31-N35-S34", "Papyrus"],
  ["Life and power", "X8-S29-S34-S40-V30", "Painted wall"],
  ["Mentuhotep", "G39-I9-Y5-N35-X1-G43-R4", "Granite"],
  ["An offering", "Aa1-X1-V30-F35-N35-D28-V31", "Limestone"],
  ["Amenemhat", "G39-I9-M17-Y5-N35-G17-F4-X1", "Painted wall"],
  ["Horus", "P6-S29-N35-G5", "Limestone"],
  ["Festive fragrance", "S29-V13-Aa2-W4", "Papyrus"],
  ["Sekhmet", "P6-S29-N35-S42-Aa1-X1", "Sandstone"],
  ["Cedar oil", "F4-X1-X1-D36-N37-Aa2", "Granite"],
  ["Khonsu", "P6-S29-N35-Aa1-N35-M23", "Limestone"],
  ["Adoration of Re", "M17-Z4-G43-A4-N35-V31-N5-Z1-R8", "Granite"],
  ["Isis the Great", "Q1-X1-H8-G36-D21-X1-R8-X1-G14", "Sandstone"],
  ["The heart", "M17-G43-F34-Z1-V31-N35-V31-O50-Z4", "Papyrus"],
  ["Gold of the gods", "I10-S43-N28-D36-C1-S12-R8-R8-R8", "Painted wall"]
];
function arabicNote(text) {
  return `<div class="ar-note" lang="ar" dir="rtl">${esc(text)}</div>`;
}
function meaning(t, library = false) {
  const original = t.english || t.translation;
  const language = library || t.english ? "English translation · المعنى بالإنجليزية" : "Source translation · المعنى بلغة المصدر";
  return `<div class="meaning">
    <div><strong>Arabic translation · الترجمة العربية</strong>
      <p class="arabic" lang="ar" dir="rtl">${esc(t.arabic || "الترجمة العربية غير متاحة لهذا النص.")}</p>
      ${t.arabic ? `<small>${t.arabic_method === "ai_edited_from_english" ? "AI-assisted wording from English." : "Machine translation."} Awaiting expert review.</small>` : ""}
    </div>
    <div><strong>${language}</strong><p dir="ltr">${esc(original || "Unavailable")}</p><small>The meaning recorded in the source collection.</small></div>
    <div><strong>Transliteration · النقل الصوتي</strong>
      <p dir="ltr">${esc(t.transliteration || "Unavailable")}</p>
      <small>Latin letters represent the signs’ sounds. The exact ancient pronunciation is unknown.</small>
    </div></div>`;
}
function readingGuide() {
  return `<details class="reading-guide" ${S.hg.guideOpen ? "open" : ""} ontoggle="if(this.isConnected) S.hg.guideOpen=this.open" dir="rtl" lang="ar"><summary>إزاي أقرأ النتيجة؟</summary>
    <dl><dt>الصورة ومربعات الكشف</dt><dd>كل مربع بيحدد مكان رمز توقّعه الموديل. اضغطي على صف في جدول الكشف لتحديد المربع.</dd>
    <dt>أكواد جاردنر وترتيب القراءة</dt><dd>كل كود زي <bdi>N35</bdi> بيمثّل علامة. ترتيب العلامات بيعتمد على الصفوف أو الأعمدة واتجاه القراءة اللي اخترتيه.</dd>
    <dt>الثقة والتشابه</dt><dd>الثقة تخص تعرّف الموديل على رمز واحد. التشابه بيقارن ترتيب الرموز بنص محفوظ. الاتنين ما بيقيسوش صحة الترجمة.</dd>
    <dt>المعنى والنقل الصوتي</dt><dd>الترجمة بتشرح المعنى. النقل الصوتي بيوضّح طريقة كتابة الأصوات بحروف لاتينية. لو مفيش تطابق كامل، ممكن تظهر معاني لأجزاء بس.</dd>
    <dt>مصدر النتيجة</dt><dd>المكتبة بتعرض ترجمة المثال المحفوظ. تحليل الصورة بيبحث بالأكواد المكتشفة، والبحث اليدوي بيستخدم الأكواد اللي كتبتيها.</dd></dl></details>`;
}
function studyLibrary(h) {
  const item = studies[h.study];
  if (!item) return `<section class="card collection">
    <h2>Inscription library</h2>
    <p>Choose a study to see its MuMMy translation, then try the detector. 15 simulated inscriptions on five surfaces · Read left to right.</p>
    ${arabicNote("اختاري نقشًا لعرض معناه المحفوظ بالعربي والإنجليزي. الصور تعليمية مصمّمة للمحاكاة، واتجاه قراءتها من اليسار لليمين.")}
    <div class="plates">${studies.map(([name, codes, surface], i) =>
      `<button class="plate" onclick="App.study(${i})">
        <img src="${img('study-'+i+'.jpg')}" alt="">
        <strong>${name}${[2,5].includes(i)?" · Try YOLO":""}</strong><small>${surface} · ${codes.split('-').length} signs · View translation →</small>
      </button>`).join("")}</div>
    <small>MuMMy training records · CC BY-SA 4.0 · Noto Sans Egyptian Hieroglyphs</small></section>`;
  const [name,codes,surface] = item;
  const t = h.studyData?.translation;
  return `<section class="card collection study-view">
    <div class="study-title"><div><small>STUDY ${String(h.study+1).padStart(2,"0")} / 15　·　${surface}</small>
      <h2>${name}</h2></div>
    <button class="btn" onclick="App.study(null)">← All inscriptions</button>
    </div>
    <div class="study-layout">
      <img class="study-image" src="${img('study-'+h.study+'.jpg')}" alt="${name} · simulated inscription">
      <div class="study-actions">
        <strong>Reference sequence</strong>
        <small>Gardiner codes in reading order, left to right.</small>
        <div class="study-codes" dir="ltr">${codes.split("-").map(c=>`<span>${esc(c)}</span>`).join("")}</div>
        <button class="btn btn-primary" onclick="App.sample('study-${h.study}.jpg', ${h.study})" ${h.busy?"disabled":""}>Analyze image with YOLO →</button>
      </div>
    </div>
    <div class="reference" aria-live="polite">
      ${!t ? esc(h.studyError || "Looking up the reference…") : t.status === "exact_match" ?
        `<div class="study-source"><strong>Reference translation</strong><small>MuMMy · Based on the saved codes, before image analysis.</small></div>
        ${meaning(t,true)}`
        : "No exact text available in the installed corpus."}
    </div>
  </section>`;
}

function page_hieroglyph() {
  const h = S.hg, r = h.result, status = h.status;
  const tabs = `<div class="studio-tabs"><div class="switcher">
    <button aria-pressed="${!h.manualMode && !h.library}" onclick="App.hgMode(false)">${g("hieroglyph")} Image analysis</button>
    <button aria-label="Image library" aria-pressed="${!!h.library}" onclick="App.hgMode('library')">${g("artifacts")} Image library</button>
    <button aria-pressed="${!!h.manualMode}" onclick="App.hgMode(true)">${g("time_capsule")} Gardiner lookup</button>
  </div><button class="system-check" onclick="App.hgDetails()" aria-expanded="${!!h.details}">
    <i class="${status?.model_loaded ? "loaded" : ""}"></i>${h.checking ? "Checking…" : status?.model_loaded ? "Detector loaded" : status?.ready ? "Check model" : "Detector unavailable"} ${h.details ? "⌃" : "⌄"}</button></div>`;
  const notice = `<div class="hg-note" role="status" ${h.details ? "" : "hidden"}>
    ${h.checking ? "Checking AI files…" : !status ? "Check AI status." : status.ready
      ? (status.model_loaded ? "Detection model loaded." : "Model files and dependencies found; weights will be checked on first analysis.")
      : esc((status.errors || []).join(" · "))}
    ${status ? (status.warnings || []).map((w) => `<div>${esc(w)}</div>`).join("") : ""}
    ${status && !status.metrics ? "<div>No evaluation report installed.</div>" : ""}
    ${status?.corpus ? `<div>${status.corpus} compatible corpus entries; ${status.arabic_records} with Arabic text.</div>` : ""}
    <button class="btn" onclick="App.hgStatus()" ${h.checking || h.busy ? "disabled" : ""}>Check status</button></div>`;
  const head = tabs + notice + readingGuide();
  if (h.library) return `<div class="hg">${head + studyLibrary(h)}</div>`;
  if (h.manualMode) return `<div class="hg">${head + manualCard(h)}</div>`;
  const upload = `<input id="hg-upload" type="file" accept=".json,.jpg,.jpeg,.png,.webp,.bmp,.tif,.tiff" hidden ${h.busy ? "disabled" : ""} onchange="App.hgFile(this.files[0])">`;
  const controls = `<div class="hg-bar">
    ${hgSelect("layout", "Inscription layout", [["rows", "Rows"], ["columns", "Columns"]])}
    ${hgSelect("direction", "Reading direction", [["rtl", "Right to left"], ["ltr", "Left to right"], ["auto", "Compare RTL / LTR"]])}
    ${h.importing ? "" : hgSelect("enhancement", "Image enhancement", [["none", "None"], ["clahe", "Local contrast"], ["denoise", "Denoise"], ["sharpen", "Sharpen"], ["clahe_denoise", "Contrast + denoise"]])}
    <button class="btn btn-primary" onclick="App.hgRun()" ${!h.file || h.busy ? "disabled" : ""}>${h.busy ? "Analyzing…" : h.importing ? "Order imported boxes" : "Analyze inscription"}</button></div>`;
  const boxes = r ? `<svg viewBox="0 0 ${r.width} ${r.height}" aria-label="Detected sign bounding boxes">${r.detections.map((d) =>
    `<rect class="${d.code === "cartouche" ? "cartouche" : ""} ${d.uncertain ? "unsure" : ""} ${h.pick === d.id ? "pick" : ""}" x="${d.box[0]}" y="${d.box[1]}" width="${d.box[2] - d.box[0]}" height="${d.box[3] - d.box[1]}" onclick="App.hgPick(${d.id})"><title>${esc(d.code)} ${Math.round(d.confidence * 100)}%</title></rect>`).join("")}</svg>` : "";
  const preview = h.importing ? `<p>${h.file.name === "sample.json" ? "Synthetic example · fixed boxes." : "Imported coordinates."} No local detection was run.</p>${r ? `<div class="hg-stage imported">${boxes}</div>` : ""}` :
    h.url ? `<div class="hg-stage"><img src="${r?.preview || h.url}" alt="Uploaded inscription" onerror="this.alt='Preview unavailable'">${boxes}</div>` : "";
  const picker = `<button type="button" class="dropzone" onclick="App.browse()">
    <span class="upload-symbol g" aria-hidden="true">𓂀</span><span class="browse">↑　Choose image</span>
    <span class="ornament">or</span><strong>Drag &amp; drop an image</strong>
    <small>JPG, PNG, WebP, BMP, TIFF · 12 MB<br>Colab JSON · 240 KB</small></button>`;
  const source = `<section class="card source"><h2><b>1</b> Upload your image</h2>${upload}
    ${h.file ? `<div class="file-line"><span>${esc(h.file.name)}</span><button class="clear" aria-label="Remove file" onclick="App.hgClear()" ${h.busy?"disabled":""}>×</button></div>` : picker}
    ${h.file ? controls + arabicNote("اختاري صفوف أو أعمدة حسب شكل النقش، وحددي اتجاه القراءة. تغيير الاتجاه ممكن يغيّر ترتيب الرموز.") : ""}
    ${h.file && studies[h.fromStudy] ? `<p>Study · ${studies[h.fromStudy][0]}</p><button class="btn" onclick="App.hgMode('library'); App.study(${h.fromStudy})">View reference translation</button>` : ""}
    ${h.error ? `<div class="hg-note" role="alert">${esc(h.error)}</div>` : ""}</section>`;
  const example = [["Bird","𓅱",20,285,340,365],["Eye","𓂀",380,270,435,395],["Seated figure","𓀀",846,200,396,490],["Water","𓈖",1248,377,410,155]];
  const demo = `<div class="illustration"><div class="relief"><img src="${img("relief.png")}" alt="Illustrated relief showing four example signs">
    ${example.map(([name,,x,y,w,z],i)=>`<button aria-label="Highlight ${name}" class="outline ${h.demoPick===i?"chosen":""}" onclick="App.demoPick(${i})" style="left:${x/16.72}%;top:${y/9.41}%;width:${w/16.72}%;height:${z/9.41}%"></button>`).join("")}</div>
    <div class="symbol-list"><strong>Example signs</strong>${example.map(([name,glyph],i)=>`<button aria-pressed="${h.demoPick===i}" onclick="App.demoPick(${i})"><span class="g">${glyph}</span><span>${name}</span></button>`).join("")}</div></div>
    <div class="example-order"><strong>Reading order</strong><span class="g">${example.map(e=>e[1]).join(' <i>→</i> ')}</span></div>`;
  const resultPanel = `<section class="card analysis"><h2><b>2</b> Analysis results <span class="result-tag">${!h.file?"Illustration":h.busy?"Processing…":r?h.importing?"Imported":"Analyzed":"Preview"}</span></h2>
    ${h.file ? preview : demo}
    ${r ? `<p class="sequence" dir="ltr"><b>Gardiner sequence</b>　${esc(r.sequence.join(" – ") || "No signs")}</p>${arabicNote("دي أكواد العلامات بالترتيب المقترح. شوفي قسم الترجمة بالأسفل لمعرفة إذا كان فيه تطابق.")}` : ""}
    </section>`;
  const help = `<div class="card guide"><div><h2>How it works</h2><p>Detected signs are ordered and checked against the local corpus for matching text.</p></div>
    <div class="flow">${[["artifacts","Image"],["eye","Detection"],["history","Order"],["time_capsule","Lookup"]].map(([key,label])=>`<span>${g(key)}${label}</span>`).join("")}</div>
    ${h.file ? `<button class="btn btn-primary" onclick="App.browse()" ${h.busy?"disabled":""}>↻　Try another image</button>` : `<button class="btn btn-primary" onclick="App.sample('sample.json')">Try sample boxes</button>`}</div>`;
  let out = head + `<div class="studio-grid">${source + resultPanel}</div>`;
  if (!r) return `<div class="hg">${out + help}</div>`;

  const byId = new Map(r.detections.map(d => [d.id, d]));
  const order = r.lines.flatMap((line, n) => line.map((id) => [n + 1, byId.get(id)]));
  const rows = order.map(([n, d], i) => ({ attrs: `onclick="App.hgPick(${d.id})" class="${h.pick === d.id ? "sel" : ""}"`,
    cells: [i + 1, n, esc(d.code), `${Math.round(d.confidence * 100)}%`, d.uncertain ? "Uncertain" : ""] }));
  for (const d of r.detections.filter(d => d.code === "cartouche")) rows.push({
    attrs: `onclick="App.hgPick(${d.id})" class="${h.pick === d.id ? "sel" : ""}"`,
    cells: ["—", "—", "cartouche", `${Math.round(d.confidence * 100)}%`, "Excluded from sequence"]
  });
  const alternatives = r.alternatives || {};
  if (Object.keys(alternatives).length) {
    out += card("Reading direction", "history",
      `<p>${r.direction ? "Suggested by a unique exact corpus sequence: " + esc(r.direction.toUpperCase()) + ". Check the image before accepting." : "Direction unresolved. The table previews RTL. Choose a direction and analyze again."}</p>` +
      Object.entries(alternatives).map(([dir, codes]) => `<p dir="ltr">${esc(dir.toUpperCase())} · ${esc(codes.join(" – "))}</p>`).join(""));
  }
  out += retrievalCard(r);
  if (h.referenceText && r.translation.status !== "exact_match") {
    out += card("Library reference · ترجمة المثال المحفوظ", "time_capsule",
      arabicNote("هذه ترجمة الأكواد المحفوظة للمثال. تحليل الصورة لم يصل إلى تطابق موثوق.") + meaning(h.referenceText, true));
  }
  out += card(`Detection results (${r.detections.length} boxes)`, "history",
    `<div class="lead">Reading order is a heuristic. ${r.input === "image" ? "Detection threshold: " + r.detection_threshold : "Imported detections"} · low confidence &lt; 50%.</div>
    ` +
    arabicNote("السطر يحدّد مجموعة القراءة. الكود اسم الرمز، والثقة تخص كشفه فقط. علامة Uncertain تعني أن الرمز غير مؤكّد.") +
    table(["#", "Line", "Code", "Confidence", "Note"], rows, { empty: "No signs detected." }));
  return `<div class="hg">${out + help}</div>`;
}

async function queryCodes(sequence) {
  const res = await fetch("/api/hieroglyph/lookup", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({sequence})});
  const data = await res.json();
  if (!res.ok) throw Error(data.error || "Lookup failed.");
  return data;
}

function manualCard(h) {
  const form = `<form onsubmit="event.preventDefault(); App.lookup()">
    <p>Enter 3–128 signs in reading order, separated by spaces or hyphens. Results come from the local corpus.</p>
    ${h.status && !h.status.corpus ? '<div class="hg-note">No corpus installed. Add corpus.jsonl or corpus.json to models/hieroglyph/ and check status.</div>' : ""}
    ${arabicNote("اكتبي أكواد الرموز بالترتيب، مثل X8-S29-S34-S40-V30، للبحث عن معنى النص في القاموس.")}
    <label class="f" for="hg-codes">Gardiner sequence</label>
    <input id="hg-codes" dir="ltr" maxlength="4096" placeholder="A1-G17-N35" value="${esc(h.codes || "")}" oninput="App.codesChanged(this.value)">
    <button class="btn btn-primary" style="margin-top:10px" ${h.looking ? "disabled" : ""}>${h.looking ? "Searching…" : "Look up codes"}</button>
    <div id="manual-result" aria-live="polite">${h.lookupError ? esc(h.lookupError) : h.manual ? retrievalCard(h.manual) : ""}</div></form>`;
  return card("Gardiner lookup", "hieroglyph", form);
}

function hStudyMatch(r) {
  const study = studies[S.hg.fromStudy];
  return study && study[1] === r.sequence.join("-");
}

function retrievalCard(r) {
  const m = r.translation;
  const sources = (m.source || []).map(source => `<li>${esc(source.source)} · ${esc(source.id)}
    ${source.license ? " · " + esc(source.license) : ""}</li>`).join("");
  const similarity = m.confidence === null ? "" : ` · ${Math.round(m.confidence * 100)}% edit-distance sign similarity (not accuracy)`;
  let reading = `<div class="hg-note">${esc(m.status.replaceAll("_", " "))}${similarity}
    <div>${esc(m.explanation)}</div></div>`;
  if (sources) reading += `<div class="lead">Corpus evidence</div><ul>${sources}</ul>`;
  if (m.status === "exact_match") {
    const origin = r.input === "manual" ? "الأكواد المكتوبة" : r.input === "image" ? "الأكواد التي اكتشفها الموديل في الصورة" : "الأكواد المستوردة من الملف";
    reading = arabicNote("مصدر المعنى هو نص محفوظ في القاموس يطابق " + origin + ".") + meaning(m, r.input === "image" && !!hStudyMatch(r)) + reading;
  } else {
    const pieces = m.fragments || [];
    reading = arabicNote(pieces.length ? "وجدنا أجزاء معروفة فقط. المعاني المحتملة أدناه لا تكوّن ترجمة كاملة للجملة." : "لم نجد ترجمة مؤكدة للنقش كله. راجعي اتجاه القراءة والأكواد أو جرّبي مثالًا من المكتبة.") +
      pieces.map(f => `<section class="fragment"><strong>Signs ${f.start}–${f.end} · ${esc(f.codes)}</strong>
        <p lang="ar" dir="rtl">${esc(f.arabic || "لا يوجد معنى عربي لهذا الجزء")}</p>
        <p dir="ltr">${esc(f.text)}</p><small>${esc(f.source)}</small></section>`).join("") + reading;
    if (m.nearest) {
      const n = m.nearest;
      reading += `<details><summary>Similar example · مثال مشابه وليس ترجمة للنقش</summary>
        <p dir="ltr">${esc(Array.isArray(n.gardiner) ? n.gardiner.join(" – ") : n.gardiner)}</p>
        <p>${esc(n.translation || n.english || "")}</p><div class="lead">${esc(n.source)} · ${esc(n.id)}</div></details>`;
    }
  }
  return card(r.input === "manual" ? "Manual sequence · " + r.sequence.join("-") : "Translation · الترجمة والمعنى", "time_capsule",
    (r.warning ? `<div class="hg-note">${esc(r.warning)}</div>` : "") + reading);
}

/* ---------------- toast, tooltip, modal ---------------- */
let toastTimer = null;
function toast(text, err = false) {
  const t = $("toast");
  t.textContent = (err ? "⚠  " : "✓  ") + text;
  t.className = "toast show" + (err ? " err" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = "toast" + (err ? " err" : "")), 3200);
}
function tip(e, text) {
  const t = $("tip");
  if (!text) { t.style.display = "none"; return; }
  t.textContent = text;
  t.style.display = "block";
  t.style.left = e.clientX + 14 + "px";
  t.style.top = e.clientY + 14 + "px";
}

/* A form modal. fields: [{name,label,type:'text'|'textarea'|'select'|'number',options:[[value,label]],value}]
 * submit(values) returns the server result; errors stay inside the modal. */
let modalSubmit = null;
function openForm(title, subtitle, fields, submit, saveText = "Save") {
  const html = fields.map((f) => {
    const id = `f_${f.name}`;
    let input;
    if (f.type === "select") {
      input = `<select id="${id}">${f.options.map(([v, l]) =>
        `<option value="${esc(v)}" ${String(v) === String(f.value ?? "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    } else if (f.type === "textarea") {
      input = `<textarea id="${id}" placeholder="${esc(f.placeholder || "")}">${esc(f.value || "")}</textarea>`;
    } else {
      input = `<input id="${id}" type="${f.type || "text"}" ${f.list ? `list="${id}_l"` : ""}
        value="${esc(f.value ?? "")}" placeholder="${esc(f.placeholder || "")}" ${f.min ? `min="${f.min}" max="${f.max}"` : ""}>` +
        (f.list ? `<datalist id="${id}_l">${f.list.map((o) => `<option value="${esc(o)}">`).join("")}</datalist>` : "");
    }
    return `<label class="f" for="${id}">${esc(f.label)}</label>${input}`;
  }).join("");
  $("modal").innerHTML = `<h2>${esc(title)}</h2>${subtitle ? `<div class="sub">${esc(subtitle)}</div>` : ""}
    <form id="modal-form" onsubmit="event.preventDefault(); App.submitModal()">${html}
      <div class="err" id="modal-err"></div>
      <div class="buttons"><button type="button" class="btn" onclick="App.closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary" id="modal-save">${esc(saveText)}</button></div>
    </form>`;
  modalSubmit = async () => {
    const values = {};
    for (const f of fields) values[f.name] = $(`f_${f.name}`).value;
    return submit(values);
  };
  $("modal-back").classList.add("open");
  const first = $("modal").querySelector("input, select, textarea");
  if (first) first.focus();
}
async function submitModal() {
  if (!modalSubmit || $("modal-save").disabled) return;
  const save = $("modal-save");
  save.disabled = true;
  const res = await modalSubmit();
  save.disabled = false;
  if (res && res.ok === false) {
    const e = $("modal-err");
    e.textContent = res.error;
    e.style.display = "block";
    return;
  }
  closeModal();
}
function closeModal() { if (actionBusy) return; $("modal-back").classList.remove("open"); modalSubmit = null; }
function confirmBox(title, text, yesText, onYes, danger = true) {
  $("modal").innerHTML = `<h2>${esc(title)}</h2><div class="sub" style="margin-top:10px">${esc(text)}</div>
    <div class="buttons"><button class="btn" onclick="App.closeModal()">Cancel</button>
    <button class="btn ${danger ? "btn-danger" : "btn-primary"}" id="confirm-yes">${esc(yesText)}</button></div>`;
  $("confirm-yes").onclick = async () => { closeModal(); await onYes(); };
  $("modal-back").classList.add("open");
}


/* ---------------- shell ---------------- */
function renderNav() {
  $("nav").innerHTML = PAGES.map(([key, label]) =>
    `${key === "dashboard" ? '<span class="museum-label">Museum</span>' : ""}<button aria-current="${S.page === key ? "page" : "false"}" aria-label="${esc(label)}" class="nav-btn ${S.page === key ? "active" : ""}" onclick="App.go('${key}')">${g(key)}<span>${esc(label)}</span></button>`).join("");
}
function renderHero() {
  const [key, , image, title, sub] = PAGES.find((p) => p[0] === S.page);
  const hero = $("hero");
  hero.style.setProperty("--hero-img", `url(${img(image)})`);
  hero.classList.toggle("studio-hero", key === "hieroglyph");
  document.title = title + " · Museum 360";
  hero.classList.toggle("big", key === "dashboard");
  $("hero-title").textContent = title;
  $("hero-tag").textContent = key === "dashboard" ? "Smart Museum Management System" : "";
  $("hero-sub").textContent = sub;
  $("today").textContent = "◷  " + new Date().toLocaleDateString("en-US",
    { weekday: "short", month: "short", day: "2-digit", year: "numeric" });
  const btn = $("undo-btn");
  btn.disabled = !S.state.can_undo;
  btn.title = S.state.can_undo ? "Undo: " + S.state.history[0].description : "Nothing to undo";
}
function render() { renderNav(); renderHero(); renderPage(); }
function renderPage() {
  const fn = { dashboard: page_dashboard, artifacts: page_artifacts, galleries: page_galleries, visitors: page_visitors,
    restoration: page_restoration, storage: page_storage, time_capsule: page_time_capsule, history: page_history, hieroglyph: page_hieroglyph }[S.page];
  $("content").innerHTML = fn();
  const zone = document.querySelector(".dropzone");
  if (zone) {
    zone.ondragover = event => { event.preventDefault(); zone.classList.add("dragging"); };
    zone.ondragleave = () => zone.classList.remove("dragging");
    zone.ondrop = event => { event.preventDefault(); App.hgFile(event.dataTransfer.files[0]); };
  }
  if (S.page === "dashboard") wireCharts();
  // Keep existing clickable tiles, quick actions and table rows keyboard operable.
  $("content").querySelectorAll("div[onclick], tr[onclick]").forEach(el => {
    el.tabIndex = 0;
    if (el.tagName === "DIV") el.setAttribute("role", "button");
    el.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); el.click(); }
    });
  });
}
function go(page) { if (!S.state || !PAGES.some(p => p[0] === page)) return; S.page = page; $("content").scrollTop = 0; window.scrollTo(0,0); render(); document.querySelector(".nav-btn.active")?.scrollIntoView({block:"nearest",inline:"nearest"}); if (page === "hieroglyph") hgStatus(); }

/* ---------------- charts (SVG) ---------------- */
function donut(parts, total) {
  const R = 52, C = 2 * Math.PI * R, gap = parts.filter((p) => p.value).length > 1 ? 4 : 0;
  let offset = 0;
  const arcs = parts.map((p) => {
    const len = total ? (C * p.value) / total : 0;
    const arc = `<circle r="${R}" cx="70" cy="70" fill="none" stroke="${p.color}" stroke-width="18"
      stroke-dasharray="${Math.max(0, len - gap)} ${C}" stroke-dashoffset="${-offset}"
      transform="rotate(-90 70 70)" data-tip="${esc(p.label)}: ${p.value} (${total ? Math.round(100 * p.value / total) : 0}%)"/>`;
    offset += len;
    return arc;
  }).join("");
  const legend = parts.map((p) => `<div style="display:flex;align-items:center;gap:10px;margin:8px 0">
      <span style="width:12px;height:12px;border-radius:3px;background:${p.color}"></span>
      <span style="flex:1">${esc(p.label)}</span>
      <b>${p.value} · ${total ? Math.round(100 * p.value / total) : 0}%</b></div>`).join("");
  return `<div style="display:flex;align-items:center;gap:22px">
    <svg width="140" height="140" viewBox="0 0 140 140" class="tipped">${arcs}
      <text x="70" y="70" text-anchor="middle" font-family="Cinzel" font-size="28" fill="#eadcc0">${total}</text>
      <text x="70" y="90" text-anchor="middle" font-size="11" fill="#b5a586">artifacts</text></svg>
    <div style="flex:1">${legend}</div></div>`;
}
function lineChart(labels, values) {
  const W = 440, H = 150, L = 30, T = 14, B = 24, Rr = 12;
  const top = Math.max(1, ...values);
  const step = Math.pow(10, Math.max(0, String(Math.floor(top)).length - 1));
  const vmax = (Math.floor(top / step) + 1) * step;
  const x = (i) => L + ((W - L - Rr) * i) / Math.max(1, values.length - 1);
  const y = (v) => T + (H - T - B) * (1 - v / vmax);
  const grid = [0, 0.5, 1].map((k) => `<line x1="${L}" x2="${W - Rr}" y1="${y(vmax * k)}" y2="${y(vmax * k)}" stroke="rgba(234,220,192,.12)"/>
    <text x="${L - 6}" y="${y(vmax * k) + 4}" text-anchor="end" font-size="11" fill="#857760">${Math.round(vmax * k)}</text>`).join("");
  const pts = values.map((v, i) => `${x(i)},${y(v)}`).join(" ");
  const area = `${x(0)},${y(0)} ${pts} ${x(values.length - 1)},${y(0)}`;
  const dots = values.map((v, i) => `<circle cx="${x(i)}" cy="${y(v)}" r="4.5" fill="#c4952f" stroke="#1b140d" stroke-width="2"/>
    <rect x="${x(i) - 22}" y="${T}" width="44" height="${H - T - B}" fill="transparent" data-tip="${esc(labels[i])}: ${v} visitors"/>
    <text x="${x(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#b5a586">${esc(labels[i])}</text>`).join("");
  const last = values.length - 1;
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" class="tipped">
    <defs><linearGradient id="fillg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#c4952f" stop-opacity=".35"/><stop offset="1" stop-color="#c4952f" stop-opacity="0"/></linearGradient></defs>
    ${grid}<polygon points="${area}" fill="url(#fillg)"/><polyline points="${pts}" fill="none" stroke="#c4952f" stroke-width="2.2" stroke-linejoin="round"/>
    ${dots}<text x="${x(last) - 8}" y="${y(values[last]) - 10}" text-anchor="end" font-size="12" font-weight="700" fill="#eadcc0">${values[last]}</text></svg>`;
}
function wireCharts() {
  document.querySelectorAll(".tipped [data-tip]").forEach((el) => {
    el.addEventListener("mousemove", (e) => tip(e, el.dataset.tip));
    el.addEventListener("mouseleave", (e) => tip(e, ""));
  });
}

/* ---------------- pages ---------------- */
function page_dashboard() {
  const s = S.state.stats;
  const stat = (title, key, value, cap) => `<div class="card stat"><div class="ring">${g(key)}</div>
    <div style="min-width:0"><div class="stat-title">${title}</div><div class="stat-value">${value.toLocaleString()}</div>
    <div class="stat-cap">${cap}</div></div></div>`;
  const events = S.state.events.filter(e => new Date(e.date.replace(" ", "T")) >= new Date()).map((e) => `<div class="event"><img src="${img(e.image)}" alt="">
      <div class="grow"><div class="event-title">${esc(e.title)}</div><div class="event-when">◷ ${fmtDate(e.date)}</div></div>
      <span class="pill pill-${esc(e.kind)}">${esc(e.kind)}</span></div>`).join("");
  const tours = S.state.tours.order.map((t) => esc(t.name)).join(" → ") || "No tours scheduled";
  const trend = S.state.visitors.trend;
  return `
  <div class="stats">
    ${stat("Total Artifacts", "artifacts", s.total_artifacts, `${s.galleries} galleries`)}
    ${stat("Exhibited", "galleries", s.exhibited, `${s.exhibited_pct}% of collection`)}
    ${stat("In Storage", "storage", s.in_storage, `${s.storage_used} / ${s.storage_capacity} shelves used`)}
    ${stat("In Restoration", "restoration", s.pending_restoration + s.under_restoration, `${s.pending_restoration} waiting · ${s.under_restoration} active`)}
    ${stat("Total Visitors", "visitors", s.total_visitors, `${s.visitors_today} today · ${s.waiting_visitors} in line`)}
  </div>
  <div class="dash-mid">
    ${card("Museum Overview", "eye", `<div class="overview"><img src="${img("dashboard_medallion.png")}" alt="">
      <div class="charts">${donut([{ label: "Exhibited", value: s.exhibited, color: "#c4952f" },
        { label: "In Storage", value: s.in_storage, color: "#5b8bd6" }], s.total_artifacts)}
        <div class="chart-title">Visitors · last 7 days (today so far)</div>${lineChart(trend.labels, trend.values)}</div></div>`)}
    ${card("Upcoming Events", "time_capsule", `${events || '<div class="empty">No upcoming events.</div>'}`)}
  </div>
  <div class="dash-bottom">
    <div class="quote"><p>“History is not just about the past,<br>but a bridge to the future.”</p></div>
    ${card("Quick Actions", "djed", `<div class="actions">
      <div class="qa" onclick="App.quick('artifacts')">${g("artifacts")}Add Artifact</div>
      <div class="qa" onclick="App.quick('visitors')">${g("visitors")}New Visitor</div>
      <div class="qa" onclick="App.quick('galleries')">${g("galleries")}Create Exhibition</div>
      <div class="qa" onclick="App.quick('restoration')">${g("restoration")}Submit Restoration</div>
      <img src="${img("bastet_statue.png")}" alt=""></div>`)}
  </div>`;
}

function page_artifacts() {
  const all = S.state.artifacts;
  const list = S.hits.artifacts ? S.hits.artifacts.map(artifact).filter(Boolean) : all;
  if (!list.some(a => a.id === S.sel.artifact)) S.sel.artifact = list[0] ? list[0].id : null;
  const rows = list.map((a) => ({
    attrs: `class="${a.id === S.sel.artifact ? "sel" : ""}" onclick="App.pick('artifact','${a.id}')" ondblclick="App.editArtifact()"`,
    cells: [`${a.image ? `<img class="thumb" src="${img(a.image)}" alt="" onerror="this.style.visibility='hidden'">` : ""}${esc(a.id)}`,
      `<span class="ellipsis" style="max-width:190px">${esc(a.name)}</span>`, esc(a.category),
      `<span class="ellipsis" style="max-width:165px">${esc(a.location_label)}</span>`,
      `<span class="${a.condition === "Good" ? "cond-good" : "cond-bad"}">${esc(a.condition === "Good" ? "Good" : a.condition.replace(" Restoration", ""))}</span>`],
  }));
  const a = artifact(S.sel.artifact);
  const detail = a ? `<div class="detail">${a.image ? `<img class="big" src="${img(a.image)}" alt="">` : ""}
      <h3>${esc(a.name)}</h3><div class="lead">${esc(a.id)} · ${esc(a.era)} · ${esc(a.category)} · ${esc(a.material)}</div>
      <p>${esc(a.description) || "<i>No description</i>"}</p>
      <div class="kv"><b>Location:</b> ${esc(a.location_label)}</div>
      <div class="kv"><b>Condition:</b> ${esc(a.condition)}</div>
      <div class="kv"><b>Time Capsule stories:</b> ${a.stories}</div></div>` : `<div class="empty">Select an artifact.</div>`;
  return `
  <div class="toolbar">
    <div class="search grow"><input id="q-art" placeholder="Search by name, era, category, material or ID…"
      value="${esc(S.q.artifacts)}" oninput="App.search('artifacts', this.value)"></div>
    <button class="btn btn-primary" onclick="App.addArtifact()">＋ Add Artifact</button>
    <button class="btn" onclick="App.editArtifact()">Edit</button>
    <button class="btn" onclick="App.moveToHall()">Move to Hall</button>
    <button class="btn" onclick="App.moveToStorage()">Move to Storage</button>
    <button class="btn btn-danger" onclick="App.deleteArtifact()">Delete</button>
  </div>
  <div class="row">
    <div class="col grow" style="flex:64"><div class="lead" style="margin:0">Showing ${list.length} of ${all.length} artifacts</div>
      ${table(["ID", "Name", "Category", "Location", "Condition"], rows, { empty: "No artifact matches the search.", style: "max-height:60vh" })}</div>
    <div style="flex:36;min-width:300px">${card("Details", "artifacts", detail)}</div>
  </div>`;
}

function page_galleries() {
  const G = S.state.galleries;
  if (S.sel.hall === null || !hall(S.sel.hall)) S.sel.hall = G.halls[0] ? G.halls[0].index : null;
  const rows = G.halls.map((h) => ({
    attrs: `class="${h.index === S.sel.hall ? "sel" : ""}" onclick="App.pick('hall',${h.index})" ondblclick="App.editHall()"`,
    cells: [h.index + 1, `<span class="ellipsis" style="max-width:150px">${esc(h.name)}</span>`, `<span class="ellipsis" style="max-width:160px">${esc(h.theme)}</span>`,
      `${h.rows} × ${h.cols}`, `${h.used} / ${h.capacity}`],
  }));
  const h = hall(S.sel.hall);
  let plan = `<div class="empty">Create a hall to see its floor plan.</div>`;
  if (h) {
    const tiles = h.cells.map((c) => {
      const a = c.artifact ? artifact(c.artifact) : null;
      return a
        ? `<div class="tile full" style="background-image:url(${img(a.image)})" title="${esc(c.code)}: ${esc(a.name)}"
             onclick="App.hallCell(${h.index},${c.row},${c.col})"><span class="code">${c.code}</span><span class="name">${esc(a.name)}</span></div>`
        : `<div class="tile free" title="${esc(c.code)}: free – click to place an artifact"
             onclick="App.hallCell(${h.index},${c.row},${c.col})"><span class="code">${c.code}</span>Free<br>+ place</div>`;
    }).join("");
    plan = `<div class="lead"><b>${esc(h.name)}</b> — ${esc(h.theme)}.</div>
      <div class="tiles" style="grid-template-columns:repeat(${h.cols},minmax(88px,1fr))">${tiles}</div>`;
  }
  return `
  <div class="toolbar"><div class="lead grow" style="margin:0">${G.halls.length} of ${G.max} hall positions used</div>
    <button class="btn btn-primary" onclick="App.addHall()">＋ Create Exhibition Hall</button>
    <button class="btn" onclick="App.editHall()">Edit Hall</button>
    <button class="btn btn-danger" onclick="App.removeHall()">Remove Hall</button></div>
  <div class="row"><div style="flex:44;min-width:0">${table(["#", "Hall", "Theme", "Size", "Occupied"], rows)}</div>
    <div style="flex:56;min-width:0">${card("Floor Plan", "galleries", plan)}</div></div>`;
}

function page_visitors() {
  const V = S.state.visitors, T = S.state.tours;
  const line = V.line.map((v, i) => ({ attrs: i === 0 ? `class="sel"` : "", cells: [i + 1, esc(v.id), esc(v.name), esc(v.ticket_type), time(v.arrived_at)] }));
  const admitted = V.admitted_today.map((v) => ({ cells: [esc(v.id), esc(v.name), esc(v.ticket_type), time(v.admitted_at)] }));
  const next = V.line[0];
  const cols = T.capacity;
  const cq = T.slots.map((t, i) => {
    const isFront = T.size && i === T.front, isRear = T.size && i === T.rear;
    const marks = [isFront ? "F" : "", isRear ? "R" : ""].filter(Boolean).join(" · ");
    return `<div class="cq-cell"><div class="cq-idx">[${i}]</div>
      <div class="cq-box ${t ? "used" : ""} ${isFront ? "front" : ""}" title="${t ? esc(t.name + " · " + t.guide) : "empty"}">
        ${t ? `<div class="t">${esc(t.time)}</div><div class="n">${esc(t.name)}</div>` : ""}</div>
      <div class="cq-mark">${marks}</div></div>`;
  }).join("");
  const cur = T.order[0];
  return `
  <div class="row" style="margin-bottom:16px">
    <div style="flex:34;min-width:280px">${card("Register Visitor", "visitors", `
      <form onsubmit="event.preventDefault(); App.register()">
        <label class="f" for="v-name">Name *</label><input id="v-name" placeholder="Full name">
        <label class="f" for="v-ticket">Ticket</label><select id="v-ticket">${TICKETS.map((t) => `<option>${t}</option>`).join("")}</select>
        <label class="f" for="v-phone">Phone</label><input id="v-phone" placeholder="Optional, digits or leading +">
        <button class="btn btn-primary btn-block" style="margin-top:14px">Join the entry line →</button></form>`)}</div>
    <div style="flex:66;min-width:0">${card("Entry Line (Queue)", "visitors", `
      <div class="lead">${V.line.length} waiting${next ? ` · next: <b>${esc(next.name)}</b>` : ""}</div>
      ${table(["Pos.", "ID", "Name", "Ticket", "Arrived"], line, { empty: "The line is empty.", style: "max-height:260px" })}`,
      `<button class="btn btn-primary" onclick="App.admit()">Admit next visitor</button>`)}</div>
  </div>
  <div class="row">
    <div style="flex:42;min-width:0">${card("Admitted Today", "dashboard", `
      <div class="lead">${V.admitted_today.length} admitted today · ${V.admitted_total} in total</div>
      ${table(["ID", "Name", "Ticket", "Admitted"], admitted, { empty: "Nobody admitted yet today.", style: "max-height:290px" })}`)}</div>
    <div style="flex:58;min-width:0">${card("Guided Tours (Circular Queue)", "eye", `
      <div>${cur ? `Next tour: <b style="color:var(--gold-hi)">${esc(cur.name)}</b> at ${esc(cur.time)} with ${esc(cur.guide)} · ${T.size}/${T.capacity} slots used` : "No tours scheduled."}</div>
      <div class="cq" style="grid-template-columns:repeat(${cols},minmax(0,1fr))">${cq}</div>
      <button class="btn btn-primary btn-block" onclick="App.runTour()">▶ Run next tour (rotate)</button>`,
      `<button class="btn" onclick="App.addTour()">＋ Add Tour</button>`)}</div>
  </div>`;
}

function page_restoration() {
  const R = S.state.restoration;
  if (!R.active.find((r) => r.id === S.sel.active)) S.sel.active = R.active[0] ? R.active[0].id : null;
  const good = S.state.artifacts.filter((a) => a.condition === "Good");
  const pending = R.pending.map((r, i) => ({ cells: [i + 1, esc(r.id), esc(r.artifact_name), `<span class="ellipsis">${esc(r.issue)}</span>`, esc(r.requested_at)] }));
  const active = R.active.map((r) => ({ attrs: `class="${r.id === S.sel.active ? "sel" : ""}" onclick="App.pick('active','${r.id}')"`,
    cells: [esc(r.id), esc(r.artifact_name), `<span class="ellipsis">${esc(r.issue)}</span>`, esc(r.started_at)] }));
  const done = R.completed.map((r) => ({ cells: [esc(r.id), esc(r.artifact_name), `<span class="ellipsis">${esc(r.issue)}</span>`, esc(r.completed_at)] }));
  return `
  <div class="row" style="margin-bottom:16px">
    <div style="flex:34;min-width:280px">${card("Submit Request", "restoration", `
      <form onsubmit="event.preventDefault(); App.submitRestoration()">
        <label class="f" for="r-art">Artifact (only artifacts in good condition)</label>
        <select id="r-art">${good.map((a) => `<option value="${a.id}">${esc(a.name)} (${a.id})</option>`).join("")}</select>
        <label class="f" for="r-issue">Damage / issue *</label><textarea id="r-issue" placeholder="e.g. cracks along the base, faded paint"></textarea>
        <button class="btn btn-primary btn-block" style="margin-top:12px">Submit to the queue →</button></form>`)}</div>
    <div style="flex:66;min-width:0">${card("Pending Requests (Queue)", "restoration", `
      <div class="lead">${R.pending.length} waiting${R.pending[0] ? ` · next: <b>${esc(R.pending[0].artifact_name)}</b>` : ""}</div>
      ${table(["Pos.", "Request", "Artifact", "Issue", "Requested"], pending, { empty: "No pending requests." })}`,
      `<button class="btn btn-primary" onclick="App.startRestoration()">Start next request</button>`)}</div>
  </div>
  <div class="row">
    <div class="grow">${card("In Progress", "restoration", `
      ${table(["Request", "Artifact", "Issue", "Started"], active, { empty: "Nothing in progress." })}`,
      `<button class="btn btn-primary" onclick="App.completeRestoration()">✓ Mark completed</button>`)}</div>
    <div class="grow">${card("Completed", "time_capsule", table(["Request", "Artifact", "Issue", "Completed"], done, { empty: "Nothing completed yet." }))}</div>
  </div>`;
}

function page_storage() {
  const st = S.state.storage;
  const tiles = st.shelves.map((sh) => {
    const a = sh.artifact ? artifact(sh.artifact) : null;
    return a
      ? `<div class="tile full ${a.condition !== "Good" ? "flag" : ""}" style="background-image:url(${img(a.image)})"
           title="${esc(sh.code)}: ${esc(a.name)} · ${esc(a.condition)}" onclick="App.shelf(${sh.index})">
           <span class="code">${sh.code}</span><span class="name">${esc(a.name)}</span></div>`
      : `<div class="tile free" title="${esc(sh.code)}: free" onclick="App.shelf(${sh.index})"><span class="code">${sh.code}</span>Free<br>+ place</div>`;
  }).join("");
  return `<div class="lead" style="font-size:15px">${st.used} of ${st.capacity} shelves occupied · ${st.capacity - st.used} free</div>
    ${card("Storage Shelves", "storage", `<div class="tiles storage-tiles" style="grid-template-columns:repeat(8,minmax(0,1fr))">${tiles}</div>`)}`;
}

function page_time_capsule() {
  const all = S.state.stories;
  const list = S.hits.stories ? S.hits.stories.map((id) => all.find((e) => e.id === id)).filter(Boolean) : all;
  if (!list.find((e) => e.id === S.sel.story)) S.sel.story = list[0] ? list[0].id : null;
  const rows = list.map((e) => {
    const a = e.artifact_id ? artifact(e.artifact_id) : null;
    return { attrs: `class="${e.id === S.sel.story ? "sel" : ""}" onclick="App.pick('story','${e.id}')"`,
      cells: [esc(e.id), `<span class="ellipsis" style="max-width:200px">${esc(e.title)}</span>`,
        `<span class="ellipsis" style="max-width:130px">${esc(e.author)}</span>`, a ? `<span class="ellipsis" style="max-width:150px">${esc(a.name)}</span>` : e.artifact_id ? `Archived reference: ${esc(e.artifact_id)}` : "—"] };
  });
  const e = all.find((x) => x.id === S.sel.story);
  const a = e && e.artifact_id ? artifact(e.artifact_id) : null;
  const reader = e ? `<h2>${esc(e.title)}</h2><div class="lead">${esc(e.id)} · by ${esc(e.author)} · ${esc(e.created_at)}${a ? ` · about ${esc(a.name)}` : ""}</div>
      ${a && a.image ? `<img src="${img(a.image)}" alt="">` : ""}<p>${esc(e.story)}</p>`
    : `<h2>Time Capsule</h2><div class="lead">Select a story to read it.</div>`;
  return `
  <div class="toolbar"><div class="search grow"><input id="q-story" placeholder="Search stories by title, text or author…"
      value="${esc(S.q.stories)}" oninput="App.search('stories', this.value)"></div>
    <button class="btn btn-primary" onclick="App.addStory()">＋ Archive a Story</button>
    <button class="btn btn-danger" onclick="App.deleteStory()">Delete</button></div>
  <div class="row"><div class="col" style="flex:48"><div class="lead" style="margin:0">${list.length} of ${all.length} stories</div>
      ${table(["ID", "Title", "Author", "Artifact"], rows, { empty: "No story matches the search." })}</div>
    <div style="flex:52;min-width:380px"><div class="reader"><div class="reader-inner">${reader}</div></div></div></div>`;
}

function page_history() {
  const H = S.state.history;
  const rows = H.map((h, i) => ({ cells: [i === 0 ? `<span class="top-tag">TOP ▸</span>` : `<span style="color:var(--muted)">${H.length - i}</span>`,
    esc(h.timestamp), esc(h.module), esc(h.description)] }));
  return `
  <div class="toolbar"><div class="lead grow" style="margin:0;font-size:15px">${H.length} actions on the stack${H.length
      ? ` · next undo: <b>${esc(H[0].description)}</b>` : " · nothing to undo (demo data is not undoable)"}</div>
    <button class="btn btn-primary" onclick="App.undo()" ${H.length ? "" : "disabled"}>↶ Undo last action</button></div>
  ${card("Activity Stack", "history", table(["Stack", "Time", "Module", "Action"], rows, { empty: "The stack is empty." }))}`;
}

/* ---------------- actions ---------------- */
function artifactForm(a) {
  return [
    { name: "name", label: "Name *", value: a ? a.name : "" },
    { name: "era", label: "Era *", value: a ? a.era : "", placeholder: "e.g. New Kingdom" },
    { name: "category", label: "Category *", value: a ? a.category : CATEGORIES[0], list: CATEGORIES },
    { name: "material", label: "Material *", value: a ? a.material : "" },
    { name: "image", label: "Photo", type: "select", value: a ? a.image : "", options: [["", "(no photo)"], ...PHOTOS.map((p) => [p, p])] },
    { name: "description", label: "Description", type: "textarea", value: a ? a.description : "" },
  ];
}
const need = (a, what = "an artifact") => { if (!a) toast(`Select ${what} first`, true); return a; };

const App = {
  reload: load, hgStatus,
  demoPick(i) { S.hg.demoPick = i; renderPage(); },
  hgMode(mode) {
    Object.assign(S.hg, {library: mode === "library", manualMode: mode === true});
    renderPage();
  },
  async study(index) {
    const h = S.hg;
    Object.assign(h, {study:index, studyData:null, studyError:""});
    renderPage();
    $("content").scrollTop = 0;
    window.scrollTo(0,0);
    if (index === null) return;
    try {
      const data = await queryCodes(studies[index][1]);
      if (h.study === index) h.studyData = data;
    } catch (err) {
      if (h.study === index) h.studyError = err.message;
    }
    if (S.page === "hieroglyph" && h.library) renderPage();
  },
  hgDetails() { S.hg.details = !S.hg.details; renderPage(); },
  browse() { $("hg-upload")?.click(); },
  hgClear() {
    if (S.hg.busy) return;
    if (S.hg.url) URL.revokeObjectURL(S.hg.url);
    Object.assign(S.hg, {file:null,url:"",importing:false,result:null,pick:null,error:""});
    renderPage();
  },
  async sample(file, studyIndex = null) {
    const h = S.hg;
    if (h.busy) return;
    const previous = h.file;
    try {
      const response = await fetch(file === "sample.json" ? "/sample.json" : img(file));
      if (!response.ok) throw Error();
      const blob = await response.blob();
      if (h.file !== previous || S.page !== "hieroglyph" || h.manualMode) return;
      if (h.busy || !!h.library !== (studyIndex !== null)) return;
      if (studyIndex !== null) {
        if (h.study !== studyIndex) return;
        Object.assign(h, {library:false, direction:"ltr", layout:"rows", enhancement:"none"});
      }
      App.hgFile(new File([blob], file, {type:blob.type}));
      if (studyIndex !== null) {
        h.fromStudy = studyIndex;
        h.referenceText = h.studyData?.translation?.status === "exact_match" ? h.studyData.translation : null;
        $("content").scrollTop = 0;
        window.scrollTo(0,0);
        await App.hgRun();
      }
      else if (h.importing) await App.hgRun();
    } catch { toast("Could not load the sample.", true); }
  },
  codesChanged(value) {
    Object.assign(S.hg, {codes: value, manual: null, lookupError: ""});
    $("manual-result").textContent = "";
  },
  async lookup() {
    const h = S.hg, sequence = h.codes || "";
    if (h.looking) return;
    Object.assign(h, {looking: true, manual: null, lookupError: ""});
    renderPage();
    try {
      const data = await queryCodes(sequence);
      if ((h.codes || "") === sequence) h.manual = data;
    } catch (err) { if ((h.codes || "") === sequence) h.lookupError = err.message; }
    finally { h.looking = false; if (S.page === "hieroglyph") renderPage(); }
  },
  hgFile(file) {
    if (!file || S.hg.busy) return;
    if (S.hg.url) URL.revokeObjectURL(S.hg.url);
    const json = file.name.toLowerCase().endsWith(".json");
    const valid = file.size > 0 && file.size <= (json ? 240 * 1024 : 12 * 1024 * 1024);
    Object.assign(S.hg, { referenceText:null, fromStudy:null, importing: valid && json, file: valid ? file : null, url: valid && !json ? URL.createObjectURL(file) : "",
      result: null, error: valid ? "" : json ? "Choose a nonempty JSON file up to 240 KB." : "Choose a nonempty image up to 12 MB.", pick: null });
    renderPage();
  },
  hgSet(key, value) { if (!S.hg.busy) { Object.assign(S.hg, { [key]: value, result: null, error: "", pick: null }); renderPage(); } },
  hgPick(id) { S.hg.pick = id; renderPage(); },
  async hgRun() {
    const h = S.hg, file = h.file;
    if (!file || h.busy) return;
    Object.assign(h, { busy: true, error: "", result: null, pick: null });
    renderPage();
    try {
      let payload;
      if (h.importing) {
        try { payload = JSON.parse(await file.text()); }
        catch { h.error = "Invalid JSON. Choose the detector export."; return; }
      }
      const res = h.importing ? await fetch("/api/hieroglyph/order", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({result: payload, layout: h.layout, direction: h.direction})
      }) : await fetch(`/api/hieroglyph/analyze?layout=${h.layout}&direction=${h.direction}&enhancement=${h.enhancement}`, { method: "POST", body: file });
      const data = await res.json();
      if (res.ok) h.result = data; else h.error = data.error || "Analysis failed.";
    } catch { h.error = "Could not reach the server. Check that python main.py is still running."; }
    finally { h.busy = false; if (S.page === "hieroglyph") { renderPage(); hgStatus(); } }
  },
  go, search: onSearch, closeModal, submitModal,
  pick(kind, id) { S.sel[kind] = id; renderPage(); },
  quick(page) {
    go(page);
    if (page === "artifacts") App.addArtifact();
    if (page === "galleries") App.addHall();
    if (page === "visitors") $("v-name").focus();
    if (page === "restoration") $("r-issue").focus();
  },
  async undo() { await act("undo"); },

  addArtifact() {
    const halls = S.state.galleries.halls.map((h) => [h.index, `${h.name} (${h.capacity - h.used} free showcases)`]);
    openForm("Add Artifact", "Fields marked * are required.",
      [...artifactForm(null), { name: "gallery", label: "Place in", type: "select", value: "", options: [["", "Storage (first free shelf)"], ...halls] }],
      async (v) => {
        const res = await act("artifact.add", v, true);
        if (res.ok) { S.q.artifacts = ""; S.hits.artifacts = null; S.sel.artifact = S.state.artifacts.at(-1).id; render(); }
        return res;
      });
  },
  editArtifact() {
    const a = need(artifact(S.sel.artifact)); if (!a) return;
    openForm(`Edit ${a.id}`, "Fields marked * are required.", artifactForm(a),
      (v) => act("artifact.update", { id: a.id, ...v }, true));
  },
  deleteArtifact() {
    const a = need(artifact(S.sel.artifact)); if (!a) return;
    confirmBox("Delete artifact", `Delete '${a.name}' (${a.id})? You can bring it back with Undo.`, "Delete",
      () => act("artifact.delete", { id: a.id }));
  },
  moveToHall(id) {
    const a = need(artifact(id || S.sel.artifact)); if (!a) return;
    const halls = S.state.galleries.halls;
    if (!halls.length) return toast("Create a hall first", true);
    const cells = [];
    for (const h of halls) for (const c of h.cells) if (!c.artifact) cells.push([`${h.index}:${c.row}:${c.col}`, `${h.name} · ${c.code}`]);
    if (!cells.length) return toast("All halls are full", true);
    openForm("Move to Hall", `${a.name} · now at ${a.location_label}`,
      [{ name: "cell", label: "Hall and showcase", type: "select", value: cells[0][0], options: cells }],
      (v) => { const [gallery, row, col] = v.cell.split(":"); return act("artifact.to_gallery", { id: a.id, gallery, row, col }, true); });
  },
  moveToStorage() {
    const a = need(artifact(S.sel.artifact)); if (!a) return;
    const free = S.state.storage.shelves.filter((s) => !s.artifact).map((s) => [s.index, s.code]);
    if (!free.length) return toast("Storage is full", true);
    openForm("Move to Storage", `${a.name} · now at ${a.location_label}`,
      [{ name: "slot", label: "Shelf", type: "select", value: free[0] ? free[0][0] : "", options: free.length ? free : [["", "Storage is full"]] }],
      (v) => act("artifact.to_storage", { id: a.id, slot: v.slot }, true));
  },

  hallForm(h) {
    return [{ name: "name", label: "Name *", value: h ? h.name : "" },
      { name: "theme", label: "Theme *", value: h ? h.theme : "" },
      { name: "rows", label: "Rows (1–6)", type: "number", value: h ? h.rows : 2, min: 1, max: 6 },
      { name: "cols", label: "Columns (1–6)", type: "number", value: h ? h.cols : 3, min: 1, max: 6 }];
  },
  addHall() {
    openForm("Create Exhibition Hall", "A hall is a grid of showcases (max 6 × 6).", App.hallForm(null), async (v) => {
      const before = new Set(S.state.galleries.halls.map((h) => h.index));
      const res = await act("gallery.add", v, true);
      if (res.ok) { const n = S.state.galleries.halls.find((h) => !before.has(h.index)); if (n) S.sel.hall = n.index; render(); }
      return res;
    });
  },
  editHall() {
    const h = need(hall(S.sel.hall), "a hall"); if (!h) return;
    openForm("Edit Hall", "A hall is a grid of showcases (max 6 × 6).", App.hallForm(h),
      (v) => act("gallery.update", { index: h.index, ...v }, true));
  },
  removeHall() {
    const h = need(hall(S.sel.hall), "a hall"); if (!h) return;
    confirmBox("Remove hall", `Remove '${h.name}'? Only empty halls can be removed.`, "Remove",
      () => act("gallery.remove", { index: h.index }));
  },
  hallCell(index, row, col) {
    const h = hall(index), c = h.cells.find((x) => x.row === row && x.col === col);
    if (c.artifact) {
      const a = artifact(c.artifact);
      return confirmBox(c.code, `${a.name} (${a.id}) is on showcase ${c.code}. Send it to storage?`, "Send to Storage",
        () => act("artifact.to_storage", { id: a.id }), false);
    }
    openForm(`Place on showcase ${c.code}`, h.name,
      [{ name: "id", label: "Artifact", type: "select", value: "",
        options: S.state.artifacts.map((a) => [a.id, `${a.name} · ${a.location_label}`]) }],
      (v) => act("artifact.to_gallery", { id: v.id, gallery: index, row, col }, true), "Place");
  },

  async register() {
    const res = await act("visitor.register", { name: $("v-name").value, ticket: $("v-ticket").value, phone: $("v-phone").value });
    if (res.ok && S.page === "visitors") $("v-name").focus();
  },
  admit() { return act("visitor.admit"); },
  runTour() { return act("tour.run"); },
  addTour() {
    openForm("Add Guided Tour", "enqueue() at the rear of the circular queue.",
      [{ name: "name", label: "Tour name *" }, { name: "time", label: "Time *", placeholder: "e.g. 04:00 PM" }, { name: "guide", label: "Guide *" }],
      (v) => act("tour.add", v, true));
  },

  submitRestoration() { return act("restoration.submit", { artifact: $("r-art").value, issue: $("r-issue").value }); },
  startRestoration() { return act("restoration.start"); },
  completeRestoration() {
    if (!S.sel.active) return toast("Select a request that is in progress", true);
    return act("restoration.complete", { id: S.sel.active });
  },

  shelf(index) {
    const sh = S.state.storage.shelves[index];
    if (sh.artifact) {
      const a = artifact(sh.artifact);
      return confirmBox(sh.code, `${a.name} (${a.id}) is on shelf ${sh.code}. Condition: ${a.condition}.`, "Exhibit in a hall…",
        () => App.moveToHall(a.id), false);
    }
    openForm(`Store on shelf ${sh.code}`, "Choose an artifact to move here.",
      [{ name: "id", label: "Artifact", type: "select", value: "", options: S.state.artifacts.map((a) => [a.id, `${a.name} · ${a.location_label}`]) }],
      (v) => act("artifact.to_storage", { id: v.id, slot: index }, true), "Store");
  },

  addStory() {
    openForm("Archive a Story", "Preserve a story for future generations.",
      [{ name: "title", label: "Title *" }, { name: "author", label: "Author *" },
        { name: "artifact", label: "About artifact", type: "select", value: "", options: [["", "(none)"], ...S.state.artifacts.map((a) => [a.id, `${a.name} (${a.id})`])] },
        { name: "story", label: "Story *", type: "textarea" }],
      async (v) => {
        const res = await act("story.add", v, true);
        if (res.ok) { S.q.stories = ""; S.hits.stories = null; S.sel.story = S.state.stories.at(-1).id; render(); }
        return res;
      });
  },
  deleteStory() {
    const e = S.state.stories.find((x) => x.id === S.sel.story);
    if (!e) return toast("Select a story first", true);
    confirmBox("Delete story", `Delete '${e.title}'? Undo can restore it.`, "Delete", () => act("story.delete", { id: e.id }));
  },
};
window.App = App;

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeModal();
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !typing) { e.preventDefault(); App.undo(); }
});
load();
