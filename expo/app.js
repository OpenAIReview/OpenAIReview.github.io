/* Explanation rating prototype.
 *
 * Votes, flags and new versions are kept in this browser (localStorage) behind
 * `Store`; swapping Store for calls to the backend is the only change needed to
 * make the data shared. Every record is an append-only event, shaped like the
 * planned Firestore collections (expo_versions, expo_votes, expo_flags).
 */
(function () {
  "use strict";
  const DATA = window.EXPO_DATA;
  const app = document.getElementById("app");

  // ------------------------------------------------------------------ store
  const Store = {
    KEY: "expo-proto-v1",
    state: null,
    load() {
      let s = null;
      try { s = JSON.parse(localStorage.getItem(this.KEY)); } catch (e) { /* private mode */ }
      this.state = s && s.events ? s : { events: [], flags: {}, voter: null };
      if (!this.state.voter) this.state.voter = "anon-" + Math.random().toString(36).slice(2, 10);
      if (!this.state.flags) this.state.flags = {};
      return this.state;
    },
    save() { try { localStorage.setItem(this.KEY, JSON.stringify(this.state)); } catch (e) { /* ignore */ } },
    add(ev) { ev.voter = this.state.voter; ev.ts = new Date().toISOString(); this.state.events.push(ev); this.save(); return ev; },
    events(type) { return this.state.events.filter((e) => e.type === type); },
    flag(versionId, kind) { return !!(this.state.flags[versionId] || {})[kind]; },
    setFlag(versionId, kind, on) {
      const f = this.state.flags[versionId] || (this.state.flags[versionId] = {});
      f[kind] = on;
      this.add({ type: "flag", version: versionId, kind, on });
    },
  };
  Store.load();

  // ------------------------------------------------------------- model utils
  const collection = (id) => DATA.collections.find((c) => c.id === id);
  const def = (name) => DATA.defs[name];
  // With one formalization, all versions explain the same Lean and may define the object
  // differently from it, so the Lean isn't shown for any of them.
  const oneLean = (name) => def(name).versions.some((v) => v.angle);
  const NO_LEAN = "The Lean isn't shown here: there is only one formalization, and these explanations may define the same object in a different way.";

  function versionsOf(name) {
    const own = Store.events("version").filter((e) => e.def === name)
      .map((e) => ({ id: e.id, author: e.author || "You", origin: "Your version", text: e.text, mine: true }));
    return def(name).versions.concat(own);
  }
  // A changed vote is a new vote event that `replaces` the old one's id; only the latest counts.
  function votesFor(name) {
    const all = Store.events("vote"), gone = new Set(all.map((e) => e.replaces).filter(Boolean));
    return all.filter((e) => e.def === name && !gone.has(e.id));
  }
  const pairKey = (a, b) => (a < b ? a + "|" + b : b + "|" + a);

  /* Bradley–Terry strengths fitted by minorization–maximization. Each version
   * also plays one win and one loss against a fixed "average" opponent of
   * strength 1, which keeps scores finite and pulls sparse ones toward 50%. */
  function rank(name) {
    const vs = versionsOf(name);
    const idx = new Map(vs.map((v, i) => [v.id, i]));
    const wins = vs.map(() => 1);
    const games = vs.map(() => []);
    const counts = vs.map(() => 0);
    for (const e of votesFor(name)) {
      const i = idx.get(e.a), j = idx.get(e.b);
      if (i === undefined || j === undefined) continue;
      const wi = e.w === "a" ? 1 : e.w === "b" ? 0 : 0.5;
      wins[i] += wi; wins[j] += 1 - wi;
      games[i].push(j); games[j].push(i);
      counts[i]++; counts[j]++;
    }
    let s = vs.map(() => 1);
    for (let it = 0; it < 100; it++) {
      s = s.map((si, i) => {
        let den = 2 / (si + 1);
        for (const j of games[i]) den += 1 / (si + s[j]);
        return wins[i] / den;
      });
    }
    const flagged = (v, k) => Store.flag(v.id, k);
    return vs.map((v, i) => ({
      v, n: counts[i], p: s[i] / (s[i] + 1), order: i,
      incorrect: flagged(v, "incorrect"), hard: flagged(v, "hard"),
    })).sort((x, y) => (x.incorrect - y.incorrect) || (y.p - x.p) || (x.order - y.order));
  }

  function pairsIn(col) {
    const out = [];
    for (const name of col.defs) {
      const vs = versionsOf(name);
      for (let i = 0; i < vs.length; i++)
        for (let j = i + 1; j < vs.length; j++) out.push({ def: name, a: vs[i], b: vs[j] });
    }
    return out;
  }
  function judgedKeys() {
    const k = new Set();
    for (const e of Store.events("vote")) k.add(e.def + "#" + pairKey(e.a, e.b));
    return k;
  }
  // Skipped pairs don't count as progress; they come back once nothing else is left.
  const skippedKeys = () => new Set(Store.events("skip").map((e) => e.def + "#" + pairKey(e.a, e.b)));
  const dunnoDefs = () => new Set(Store.events("dunno").map((e) => e.def));

  function nextPair(col, avoidDef) {
    const judged = judgedKeys(), dunno = dunnoDefs();
    let open = pairsIn(col).filter((p) => !judged.has(p.def + "#" + pairKey(p.a.id, p.b.id)) && !dunno.has(p.def));
    if (!open.length) return null;
    const skipped = skippedKeys(), fresh = open.filter((p) => !skipped.has(p.def + "#" + pairKey(p.a.id, p.b.id)));
    if (fresh.length) open = fresh;
    // Prefer a different definition from the last pair, then the least-compared definition.
    const varied = open.filter((p) => p.def !== avoidDef);
    if (varied.length) open = varied;
    const load = (p) => votesFor(p.def).length;
    const min = Math.min(...open.map(load));
    const pool = open.filter((p) => load(p) === min);
    const p = pool[Math.floor(Math.random() * pool.length)];
    return Math.random() < 0.5 ? p : { def: p.def, a: p.b, b: p.a };
  }
  function colStats(col) {
    const pairs = pairsIn(col), judged = judgedKeys(), dunno = dunnoDefs();
    const mine = pairs.filter((p) => judged.has(p.def + "#" + pairKey(p.a.id, p.b.id)) || dunno.has(p.def)).length;
    return {
      pairs: pairs.length, mine,
      versions: col.defs.reduce((n, d) => n + versionsOf(d).length, 0),
      votes: col.defs.reduce((n, d) => n + votesFor(d).length, 0),
      lonely: col.defs.filter((d) => versionsOf(d).length < 2).length,
    };
  }

  // ---------------------------------------------------------------- render
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function tex(src, display) {
    try { return katex.renderToString(src, { displayMode: display, throwOnError: false, strict: "ignore" }); }
    catch (e) { return "<code>" + esc(src) + "</code>"; }
  }

  /* A small Markdown subset (paragraphs, lists, bold, italic, code) with
   * $…$ and $$…$$ math. Math is cut out first so `*` inside it stays math. */
  function md(text, inline) {
    const math = [];
    const hold = (html) => "\u0000" + (math.push(html) - 1) + "\u0000";
    let s = String(text || "")
      .replace(/\$\$([\s\S]+?)\$\$/g, (_, m) => hold(tex(m.trim(), true)))
      .replace(/\\\[([\s\S]+?)\\\]/g, (_, m) => hold(tex(m.trim(), true)))
      .replace(/\$((?:\\.|[^$\\])+?)\$/g, (_, m) => hold(tex(m, false)))
      .replace(/`([^`]+)`/g, (_, m) => hold("<code>" + esc(m) + "</code>"));
    s = esc(s)
      .replace(/\*\*([\s\S]+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^\w*])\*([^*\n]+?)\*(?!\w)/g, "$1<em>$2</em>");
    const put = (h) => h.replace(/\u0000(\d+)\u0000/g, (_, i) => math[+i]);
    if (inline) return put(s.replace(/\n+/g, " "));
    const blocks = s.split(/\n\s*\n/).map((b) => b.trim()).filter(Boolean);
    return put(blocks.map((b) => {
      const lines = b.split("\n");
      if (lines.every((l) => /^\s*\d+\.\s/.test(l) || /^\s{2,}/.test(l)))
        return "<ol>" + lines.join("\n").split(/\n(?=\s*\d+\.\s)/).map((l) => "<li>" + l.replace(/^\s*\d+\.\s/, "") + "</li>").join("") + "</ol>";
      if (lines.every((l) => /^\s*[-*]\s/.test(l) || /^\s{2,}/.test(l)))
        return "<ul>" + lines.join("\n").split(/\n(?=\s*[-*]\s)/).map((l) => "<li>" + l.replace(/^\s*[-*]\s/, "") + "</li>").join("") + "</ul>";
      return "<p>" + b.replace(/\n/g, " ") + "</p>";
    }).join(""));
  }

  function lean(src) {
    // Show only the code: drop every comment (block, doc and line), then squeeze blank lines.
    src = src.replace(/\/-[\s\S]*?-\//g, "").replace(/(^|[^"\w])--[^\n]*/g, "$1")
      .replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").trim();
    // A small Lean tokenizer, colored like a code editor (VS Code Light+).
    const DECL = new Set(["def", "theorem", "lemma", "structure", "inductive", "abbrev", "class", "instance", "axiom", "opaque"]);
    const KW = new Set([...DECL, "noncomputable", "private", "protected", "where", "fun", "by", "let", "have", "show", "match",
      "with", "namespace", "section", "end", "open", "variable", "universe", "attribute", "deriving", "if", "then", "else",
      "do", "return", "in", "at", "from", "extends", "mutual", "scoped", "local", "export", "import", "calc", "exact",
      "intro", "simp", "rfl", "sorry"]);
    const TYPES = new Set(["Prop", "Type", "Sort"]);
    const tok = /(\/-[\s\S]*?-\/)|(--[^\n]*)|("(?:[^"\\\n]|\\.)*")|(@\[[^\]\n]*\])|([A-Za-z_À-ɏͰ-Ͽᴀ-ᶿ⁰-₟][\w'.!?À-ɏͰ-Ͽᴀ-ᶿ⁰-₟₀-₉]*)|(\b\d+(?:\.\d+)?\b)|([ℕℤℚℝℂ𝕜])|(:=|=>|←|→|↔|∀|∃|λ|∧|∨|¬|≤|≥|≠|∈|∉|⊆|∑|∏|∫|∘|⁻¹|•|⬝)/gu;
    let out = "", last = 0, prevDecl = false, m;
    const span = (c, s) => `<span class="${c}">${esc(s)}</span>`;
    while ((m = tok.exec(src))) {
      out += esc(src.slice(last, m.index)); last = tok.lastIndex;
      const [s, block, line, str, attr, id, num, bb, op] = m;
      if (block || line) out += span("cm", s);
      else if (str) out += span("str", s);
      else if (attr) out += span("attr", s);
      else if (id) {
        if (prevDecl) { out += span("fn", s); prevDecl = false; continue; }
        if (KW.has(s)) { out += span("kw", s); prevDecl = DECL.has(s); continue; }
        out += TYPES.has(s) || /^[A-Z]/.test(s.split(".").pop()) ? span("ty", s) : esc(s);
      }
      else if (num) out += span("num", s);
      else if (bb) out += span("ty", s);
      else if (op) out += span("op", s);
      if (!id) prevDecl = prevDecl && /^\s*$/.test(s);
    }
    return out + esc(src.slice(last));
  }

  const pct = (p) => Math.round(p * 100) + "%";
  const plural = (n, w) => n + " " + w + (n === 1 ? "" : "s");
  let toastTimer;
  function toast(msg) {
    const t = document.getElementById("toast");
    t.textContent = msg; t.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
  }

  // ------------------------------------------------------------------ views
  const LEDE = "Prove2me formalizes mathematics in Lean, and every definition comes with a natural-language explanation. " +
    "Many concepts are formalized again and again, each with its own explanation. Your votes decide which explanation " +
    "Prove2me shows first.";

  function viewHome() {
    document.title = "All collections · Help Prove2me improve its definitions";
    const card = (c) => {
      const st = colStats(c);
      const progress = st.pairs ? st.mine / st.pairs : 0;
      return `<a class="row" href="#/c/${c.id}">
        <div class="main">
          <div class="field">${esc(c.area)}</div>
          <div class="title inline-math">${md(c.title, true)}</div>
          ${c.paper ? `<div class="paper">${esc(c.paper)}</div>` : ""}
        </div>
        <div class="count">
          <div>${st.pairs ? `<b>${st.mine}</b>/${st.pairs} pairs` : "Needs more versions"}</div>
          <div class="bar" title="Pairs you have rated"><i style="width:${pct(progress)}"></i></div>
        </div>
      </a>`;
    };
    const playable = (c) => (colStats(c).pairs ? 0 : 1);
    const lists = DATA.collections.filter((c) => c.kind === "review").map(card).join("");
    const proofs = DATA.collections.filter((c) => !c.kind)
      .sort((a, b) => (b.featured - a.featured) || (playable(a) - playable(b))).map(card).join("");
    app.innerHTML = `
      <section class="hero">
        <h1>Help Prove2me improve its definitions</h1>
        <p class="lede">${LEDE}</p>
        <div class="steps">
          <div class="step"><span class="n">1</span>Pick a proof (the definitions it uses) or a concept that many papers define.</div>
          <div class="step"><span class="n">2</span>Read two explanations of one definition, check them against their Lean when it is shown, and click the clearer one.</div>
        </div>
      </section>
      <div class="wrap">
        ${lists ? `<h2 class="home-label">Definitions</h2>
        <div class="list">${lists}</div>` : ""}
        <h2 class="home-label"${lists ? ' style="margin-top:44px"' : ""}>Proofs</h2>
        <div class="list">${proofs}</div>
      </div>`;
  }

  function viewCollection(c) {
    document.title = c.title.replace(/\$/g, "") + " — Explain";
    const st = colStats(c);
    const left = st.pairs - st.mine;
    const items = c.defs.map((name, i) => {
      const d = def(name), r = rank(name), best = r[0];
      const status = r.length < 2
        ? `<span class="needs">Needs a second version</span>`
        : "";
      const warn = best.incorrect ? `<span class="warnflag">You flagged this version as incorrect</span>` : "";
      const to = `#/c/${c.id}/d/${encodeURIComponent(name)}${r.length >= 2 ? "/rate" : ""}`;
      return `<article class="def-item clickable">
        <div class="top"><a class="dtitle inline-math stretch" href="${to}" title="${r.length >= 2 ? "Rate its versions" : "See its Lean"}">${md(d.title, true)}</a></div>
        <div class="body"><div class="prose clamp" id="cl-${i}">${md(best.v.text)}</div></div>
        <div class="foot">${status}${warn}<span class="spacer"></span>
          <button class="linkbtn" data-clamp="cl-${i}">Show all</button>
          <a href="#/c/${c.id}/d/${encodeURIComponent(name)}">${r.length < 2 ? "Lean" : "All versions"} →</a></div>
      </article>`;
    }).join("");
    app.innerHTML = `<div class="wrap"><div class="narrow">
      <div class="crumb"><a href="#/all">All collections</a> / ${esc(c.area)}</div>
      <header class="col-head">
        <h1 class="inline-math">${md(c.title, true)}</h1>
        <div class="statement"><div class="tag">${c.kind === "review" ? "About this list" : "Theorem"}</div><div class="prose">${md(c.statement)}</div></div>
        ${c.url ? `<div class="byline">Formalized by ${esc(c.author)} · <a href="${esc(c.url)}" target="_blank">View on Prove2me ↗</a></div>` : ""}
        <div class="cta-row">
          ${left > 0 ? `<a class="btn" href="#/c/${c.id}/rate">Start rating →</a>` : `<button class="btn" disabled>Start rating</button>`}
        </div>
      </header>
      ${items}
    </div></div>`;
    app.querySelectorAll("[data-clamp]").forEach((b) => {
      const el = document.getElementById(b.dataset.clamp);
      if (el.scrollHeight <= el.clientHeight + 4) { el.classList.add("open"); b.remove(); return; }
      b.onclick = () => { el.classList.toggle("open"); b.textContent = el.classList.contains("open") ? "Show less" : "Show all"; };
    });
  }

  let current = null; // the pair on screen
  let lastDef = null;

  // Rate a whole collection, or (with `name`) only the versions of one definition.
  // Every definition with at least two versions, in collection order: the concepts one can rate.
  function concepts() {
    const seen = new Set(), out = [];
    DATA.collections.forEach((c) => c.defs.forEach((n) => {
      if (seen.has(n) || !def(n) || def(n).versions.length < 2) return;
      seen.add(n); out.push({ c, n });
    }));
    return out;
  }
  const rateHref = (x) => `#/c/${x.c.id}/d/${encodeURIComponent(x.n)}/rate`;

  // Level navigation: previous / next level, and a dropdown of every level in order.
  // The "i / N" button with the list of all definitions, left of the breadcrumb.
  function levelMenu(cur) {
    const ls = levels(), i = ls.findIndex((x) => x.n === cur);
    const items = ls.map((x, k) => `<a class="lvl${k === i ? " current" : ""}" href="${esc(rateHref(x))}">` +
      `<span class="k">${k + 1}</span><span class="t inline-math">${md(def(x.n).title, true)}</span>` +
      `${unfinished(x) ? "" : `<span class="ok" title="All pairs rated">✓</span>`}</a>`).join("");
    return `<div class="burger-wrap">
      <button class="btn ghost burger" id="level-menu-btn" aria-haspopup="true" aria-expanded="false" title="All definitions" aria-label="All definitions">
        <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 4h12M2 8h12M2 12h12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
      </button>
      <div class="level-menu" id="level-menu" hidden>${items}</div>
    </div>`;
  }

  function conceptNav(cur) {
    const ls = levels(), i = ls.findIndex((x) => x.n === cur);
    // ← and → on the keyboard do the same; the key chips say so.
    const arrow = (d) => `<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    const btn = (id, k, label, d) => {
      const inner = id === "prev-level" ? `${arrow(d)}Previous<kbd>←</kbd>` : `<kbd>→</kbd>Next${arrow(d)}`;
      return ls[k] ? `<a class="btn ghost arrow key" id="${id}" href="${rateHref(ls[k])}" title="${label}" aria-label="${label}">${inner}</a>`
        : `<span class="btn ghost arrow key disabled" aria-label="${label}">${inner}</span>`;
    };
    return `<div class="concept-nav">${btn("prev-level", i - 1, "Previous definition (←)", "M13 8H3M7 4 3 8l4 4")}
      ${btn("next-level", i + 1, "Next definition (→)", "M3 8h10M9 4l4 4-4 4")}</div>`;
  }

  // The order concepts are played in, like game levels. Each concept gets four scores in [0, 1]
  // and the levels are sorted by their mean, highest first:
  //   ease         short to read: percentile of median explanation length + ⅓ median Lean length
  //   significance rank r on Prove2me's review list (N ≈ 500 definitions): 1 − ½·log r / log N, so
  //                #1 → 1, #30 → .73, #N → .5; Definitions not on the list (concepts many papers
  //                formalize) .6; definitions specific to one proof .3. Until we compute our own PageRank.
  //   variance     versions differ: percentile of mean word-set (Jaccard) distance × (longest/shortest)^¼
  //   standalone   share of versions understandable without their paper (Sonnet's check)
  let LEVELS = null;
  function sig(x) {
    if (x.c.kind !== "review") return 0.3;
    const r = def(x.n).p2mRank, N = DATA.p2mListSize || 500;
    return r ? 1 - 0.5 * Math.log(r) / Math.log(N) : 0.6;
  }
  function levels() {
    if (LEVELS) return LEVELS;
    const med = (xs) => { xs = xs.slice().sort((a, b) => a - b); return xs[Math.floor(xs.length / 2)] || 0; };
    const words = (t) => new Set(t.toLowerCase().match(/[a-z]{3,}/g) || []);
    const spread = (vs) => {
      const W = vs.map((v) => words(v.text)), L = vs.map((v) => v.text.length);
      let sum = 0, k = 0;
      for (let i = 0; i < W.length; i++) for (let j = i + 1; j < W.length; j++) {
        let inter = 0; W[i].forEach((w) => W[j].has(w) && inter++);
        sum += 1 - inter / Math.max(1, W[i].size + W[j].size - inter); k++;
      }
      return (k ? sum / k : 0) * Math.pow(Math.max(...L) / Math.max(1, Math.min(...L)), 0.25);
    };
    const all = concepts().map((x) => {
      const vs = def(x.n).versions;
      return Object.assign(x, {
        len: med(vs.map((v) => v.text.length)) + med(vs.map((v) => (v.lean || "").length)) / 3,
        spread: spread(vs),
        sig: sig(x),
        standalone: vs.filter((v) => v.selfContained !== false).length / vs.length,
      });
    });
    // Percentile of each value among all concepts (0 = lowest, 1 = highest).
    const pct = (key) => { const xs = all.map((x) => x[key]).sort((a, b) => a - b);
      return (v) => xs.length > 1 ? xs.indexOf(v) / (xs.length - 1) : 1; };
    const lenP = pct("len"), sprP = pct("spread");
    all.forEach((x) => { x.score = ((1 - lenP(x.len)) + x.sig + sprP(x.spread) + x.standalone) / 4; });
    return (LEVELS = all.sort((a, b) => b.score - a.score));
  }
  const unfinished = (x) => { const st = colStats(Object.assign({}, x.c, { defs: [x.n] })); return st.mine < st.pairs; };
  // The next level after `cur` (or the first, with no `cur`) that still has unrated pairs.
  function nextLevel(cur) {
    const ls = levels(), i = cur ? ls.findIndex((x) => x.n === cur) : -1;
    return ls.slice(i + 1).find(unfinished) || ls.slice(0, Math.max(i, 0)).find(unfinished) || null;
  }

  function viewRate(c, name, landing) {
    const col = name ? Object.assign({}, c, { defs: [name] }) : c;
    const key = name ? c.id + "/" + name : c.id;
    const back = name ? `#/c/${c.id}/d/${encodeURIComponent(name)}` : `#/c/${c.id}`;
    const crumb = `<a href="#/all">All collections</a> / <a href="#/c/${c.id}">${esc(c.area)}</a> / ${name ? `<a href="${back}">${esc(name)}</a> / ` : ""}Rate`;
    const intro = `<section class="intro">
        <h1>Help Prove2me improve its definitions</h1>
        <p class="lede">${LEDE}<span class="lede-next">${landing ? "Start with" : "Now rating"} <b class="inline-math">${md(name ? def(name).title : c.title, true)}</b>: click the explanation you find clearer.</span></p>
      </section>`;
    document.title = landing ? "Help Prove2me improve its definitions"
      : "Rate · " + (name ? def(name).title : c.title).replace(/\$/g, "") + " — Explain";
    const st = colStats(col);
    const p = current && current.col === key && !current.done ? current : null;
    const pair = p || nextPair(col, lastDef);
    if (!pair) {
      current = null;
      const nx = name ? nextLevel(name) : null;
      app.innerHTML = `<div class="wrap"><div class="narrow">
        ${intro}<div class="crumb">${crumb}</div>
        ${st.pairs ? `<div class="done"><h2>You've rated every pair ${name ? "for this definition" : "here"}</h2>
          <p>Thanks! Your votes are in.${nx ? ` Next up: <b class="inline-math">${md(def(nx.n).title, true)}</b>.` : ""}</p>
          ${nx ? `<a class="btn" href="${rateHref(nx)}">Next concept →</a> &nbsp; ` : ""}<a class="btn${nx ? " ghost" : ""}" href="${back}">See the rankings</a>` : `<div class="done"><h2>Nothing to compare yet</h2>
          <p>This has only one formalization so far, so there is nothing to compare.</p>
          <a class="btn" href="${back}">Back</a>`}${landing ? "" : ` &nbsp; <a class="btn ghost" href="#/all">Other collections</a>`}</div>
      </div></div>`;
      return;
    }
    current = Object.assign({ col: key, done: false }, pair);
    const d = def(pair.def);
    const card = (v, L) => `<div class="pair-col"><div class="choice pickable" id="card-${L}" data-pick="${L}" title="Choose ${L.toUpperCase()} as clearer (key ${L.toUpperCase()})">
        <div class="ch-head"><span class="letter">${L.toUpperCase()}</span><span class="who" id="who-${L}"></span></div>
        <div class="prose">${md(v.text)}</div>
      </div></div>`;
    const leanSide = (v, L) => `<div class="lean-side" data-side="${L}">
        ${v.lean ? `<pre class="code">${lean(v.lean)}</pre>` : `<div class="none">No Lean for this version.</div>`}
      </div>`;
    app.innerHTML = `<div class="wrap wide">
      ${intro}
      <div class="rate-top">
        <div class="crumb-row">${levelMenu(pair.def)}<div class="crumb" style="margin:0">${crumb}</div></div>
        <div class="progress"><span>${st.mine} of ${st.pairs} pairs rated</span><div class="bar"><i style="width:${pct(st.pairs ? st.mine / st.pairs : 0)}"></i></div></div>
      </div>
      <div class="q">
        ${d.area ? `<div class="area-tag">${esc(d.area)}</div>` : ""}
        <h2 class="inline-math">${md(d.title, true)}</h2>
      </div>
      ${proofContext(c)}
      <div class="pair ${oneLean(pair.def) ? "" : "quad"}">${oneLean(pair.def)
        ? `${card(pair.a, "a")}${card(pair.b, "b")}<div class="lean-note">${NO_LEAN}</div>`
        : `${leanSide(pair.a, "a")}${card(pair.a, "a")}${card(pair.b, "b")}${leanSide(pair.b, "b")}`}
      <div id="act">
        <div class="why"><textarea id="why" rows="1" maxlength="400" placeholder="Why? (optional) e.g. “B defines the gap before using it”"></textarea></div>
        <div class="subactions">
          <button id="skip">Skip this pair <kbd>S</kbd></button>
        </div>
      </div></div>
      ${d.lean ? `<details class="lean"><summary>Lean source of <code>${esc(pair.def)}</code></summary><pre class="code">${lean(d.lean)}</pre></details>` : ""}
      ${conceptNav(pair.def)}
    </div>`;

    app.querySelector("#level-menu-btn").onclick = (e) => { e.stopPropagation(); toggleLevelMenu(); };
    app.querySelectorAll("[data-flag]").forEach((b) => b.onclick = () => {
      const on = !b.classList.contains("on");
      b.classList.toggle("on", on);
      Store.setFlag(b.dataset.v, b.dataset.flag, on);
      if (on) toast(b.dataset.flag === "incorrect" ? "Flagged as not matching the Lean" : "Flagged as hard to follow");
    });
    app.querySelectorAll("[data-w]").forEach((b) => b.onclick = () => vote(b.dataset.w));
    app.querySelectorAll("[data-pick]").forEach((el) => el.onclick = (e) => {
      // Don't vote when opening the Lean, following a link, or selecting text.
      if (e.target.closest("details, a, button") || String(window.getSelection())) return;
      vote(el.dataset.pick);
    });
    document.getElementById("skip").onclick = skip;
  }

  function vote(w) {
    if (!current) return;
    // After voting, clicking the other card (or pressing its key) switches the vote.
    const prev = current.vote;
    if (current.done && (!prev || prev.w === w)) return;
    const why = (document.getElementById("why") || {}).value || "";
    current.vote = Store.add({ type: "vote", id: "vote-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
      def: current.def, a: current.a.id, b: current.b.id, w, why: why.trim(), ...(prev ? { replaces: prev.id } : {}) });
    const A = document.getElementById("card-a"), B = document.getElementById("card-b");
    A.classList.remove("pickable", "win", "lose"); B.classList.remove("pickable", "win", "lose");
    if (w === "a") { A.classList.add("win"); B.classList.add("lose"); }
    if (w === "b") { B.classList.add("win"); A.classList.add("lose"); }
    A.title = w === "a" ? "Your choice" : "Switch your vote to A";
    B.title = w === "b" ? "Your choice" : "Switch your vote to B";
    if (prev) return;
    current.done = true; lastDef = current.def;
    const who = (v) => [v.origin, v.angle, v.author].filter(Boolean).join(" · ");
    document.getElementById("who-a").textContent = who(current.a);
    document.getElementById("who-b").textContent = who(current.b);
    document.getElementById("act").innerHTML = `<div class="reveal">
      <button class="btn" id="next">Next pair <span style="opacity:.75;font-weight:500;margin-left:4px">Enter</span></button>
    </div>`;
    document.getElementById("next").onclick = render;
  }

  function skip() {
    if (!current || current.done) return;
    Store.add({ type: "skip", def: current.def, a: current.a.id, b: current.b.id });
    current.done = true; lastDef = current.def;
    render();
  }

  // For a proof collection: the theorem the definitions are used to prove, to read them against.
  function proofContext(c, left) {
    if (c.kind || !c.statement) return "";
    return `<div class="proof-ctx${left ? " left" : ""}"><div class="prose">${md(c.statement)}</div></div>`;
  }

  function viewDef(c, name) {
    const d = def(name);
    if (!d) return viewHome();
    document.title = name + " — Explain";
    const r = rank(name);
    const list = r.map((x, i) => `<div class="version ${i === 0 && r.length > 1 ? "best" : ""}">
        <div class="v-head"><span class="rank">#${i + 1}</span>
          <span class="pill ${x.v.mine ? "" : "grey"}">${esc(x.v.origin)}</span>${x.v.angle ? `<span class="pill grey">${esc(x.v.angle)}</span>` : ""}<span>${esc(x.v.author)}</span>
          ${i === 0 ? '<span class="pill">Shown by default</span>' : ""}</div>
        <div class="prose">${md(x.v.text)}</div>
        <div class="v-foot">
          <span class="score" title="Bradley–Terry estimate of how often this version beats an average one">
            <span class="bar"><i style="width:${pct(x.p)}"></i></span>${x.n ? `preferred ${pct(x.p)} · ${plural(x.n, "comparison")}` : "not compared yet"}</span>
          ${x.incorrect ? '<span class="warnflag">⚑ You flagged: doesn\'t match the Lean</span>' : ""}
          ${x.hard ? '<span class="needs">You flagged: too hard to follow</span>' : ""}
        </div>
        ${x.v.lean && !oneLean(name) ? `<details class="lean inner bottom"><summary>Lean · <a href="${esc(x.v.url)}" target="_blank">Prove2me ↗</a></summary><pre class="code">${lean(x.v.lean)}</pre></details>` : ""}
      </div>`).join("");
    app.innerHTML = `<div class="wrap">
      <div class="crumb"><a href="#/all">All collections</a> / <a href="#/c/${c.id}">${esc(c.area)}</a> / ${esc(name)}</div>
      <div class="q" style="text-align:left;max-width:none;margin:0 0 22px">
        ${d.area ? `<div class="area-tag">${esc(d.area)}</div>` : ""}
        <h2 class="inline-math">${md(d.title, true)}</h2>
        <div class="sub">${d.url ? `<code>${esc(name)}</code> · formalized by ${esc(d.author)} · <a href="${esc(d.url)}" target="_blank">Prove2me ↗</a>` : `${esc(d.author)}, each from a different paper; open “Lean” under a version to see that paper's definition`}</div>
      </div>
      ${proofContext(c, true)}
      <div class="${d.lean ? "sbs" : "narrow"}">
        <div>
          ${list}
          ${oneLean(name) ? `<p class="lean-note" style="margin-top:18px">${NO_LEAN}</p>` : d.lean ? "" : `<p class="proto-note" style="margin-top:18px">New versions of this object come from new formalizations on Prove2me.</p>`}
          <div class="compose" ${d.lean ? "" : 'hidden'}>
            <h3>Write a clearer version</h3>
            <p class="hint">Explain <code>${esc(name)}</code> so that someone outside the area can follow it, without changing its meaning. Markdown and LaTeX math (<code>$…$</code>, <code>$$…$$</code>) are supported.</p>
            <textarea id="draft" placeholder="A stochastic bandit is…"></textarea>
            <div class="preview prose" id="preview"></div>
            <div class="row"><input id="author" maxlength="60" placeholder="Your name (optional)">
              <button class="btn" id="submit">Submit version</button>
              ${r.length >= 2 ? `<a class="btn ghost" href="#/c/${c.id}/d/${encodeURIComponent(name)}/rate">Rate this definition</a>` : ""}</div>
          </div>
        </div>
        ${d.lean ? `<aside class="leanpane">
          <div class="lp-head"><span>Lean source</span><span style="font-weight:500">${esc(d.source || "").slice(0, 80)}</span></div>
          <pre class="code">${lean(d.lean)}</pre>
        </aside>` : ""}
      </div>
    </div>`;
    const draft = document.getElementById("draft"), prev = document.getElementById("preview");
    let t;
    draft.oninput = () => { clearTimeout(t); t = setTimeout(() => { prev.innerHTML = draft.value.trim() ? md(draft.value) : ""; }, 150); };
    document.getElementById("submit").onclick = () => {
      const text = draft.value.trim();
      if (text.length < 20) { toast("Write at least a sentence or two."); draft.focus(); return; }
      const id = name + "--u" + Date.now().toString(36);
      Store.add({ type: "version", def: name, id, text, author: document.getElementById("author").value.trim() || "You" });
      toast("Version added. It will appear in new pairs.");
      viewDef(c, name);
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
  }

  // ----------------------------------------------------------------- router
  function render() {
    const parts = (location.hash.replace(/^#\/?/, "") || "").split("/").map(decodeURIComponent);
    const c = parts[0] === "c" ? collection(parts[1]) : null;
    const first = !c && !parts[0] ? (nextLevel(null) || levels()[0]) : null;
    if (first) viewRate(first.c, first.n, true);
    else if (!c) viewHome();
    else if (parts[2] === "rate") viewRate(c);
    else if (parts[2] === "d" && parts[4] === "rate") viewRate(c, parts[3]);
    else if (parts[2] === "d") viewDef(c, parts[3]);
    else viewCollection(c);
  }
  window.addEventListener("hashchange", () => { current = null; render(); window.scrollTo(0, 0); });

  // The burger menu of every definition (level) on a rating page.
  function toggleLevelMenu(open) {
    const menu = document.getElementById("level-menu"), btn = document.getElementById("level-menu-btn");
    if (!menu) return;
    open = open === undefined ? menu.hidden : open;
    menu.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    if (open) { const cur = menu.querySelector(".current"); if (cur) menu.scrollTop = cur.offsetTop - menu.clientHeight / 2; }
  }
  document.addEventListener("click", (e) => { if (!e.target.closest(".burger-wrap")) toggleLevelMenu(false); });
  document.addEventListener("keydown", (e) => {
    const menu = document.getElementById("level-menu");
    if (menu && !menu.hidden && e.key === "Escape") { toggleLevelMenu(false); return; }
    const onLanding = !location.hash.replace(/^#\/?/, "");
    if (!(location.hash.endsWith("/rate") || onLanding) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (/INPUT|TEXTAREA/.test(document.activeElement.tagName)) {
      if (e.key === "Escape") document.activeElement.blur();
      return;
    }
    if (current && current.done && e.key === "Enter") { e.preventDefault(); render(); return; }
    // ← / → move between definitions; A / B pick a card, ↓ calls it a tie.
    const nav = { ArrowLeft: "prev-level", ArrowRight: "next-level" }[e.key];
    if (nav) { const el = document.getElementById(nav); if (el) { e.preventDefault(); location.hash = el.getAttribute("href"); } return; }
    const map = { a: "a", A: "a", b: "b", B: "b", ArrowDown: "tie" };
    if (map[e.key]) { e.preventDefault(); vote(map[e.key]); }
    else if (e.key === "s" || e.key === "S") skip();
  });

  render();
})();
