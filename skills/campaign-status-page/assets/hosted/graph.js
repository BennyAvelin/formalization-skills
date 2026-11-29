// Proof graph: every node of the proof graph on a canvas, one band per area,
// placed left to right by dependency depth. Route and ordering-only edges are dashed;
// nodes the campaign would dispatch now carry a ring.

dash.calc('graph_nodes', {
  inputs: ['status'],
  title: 'Proof graph nodes',
  description: 'Every graph node with its state, its depth (the longest chain of dependencies, routes included, below it), how many nodes it rests on directly and in all, how many of those are still open, how many nodes use it, whether it is ready to dispatch (unknown when the export has no readiness), and what it waits on.',
  fn: (status) => {
    const nodes = (Array.isArray(status) ? status : []).filter((r) => r.kind === 'node');
    const byId = new Map(nodes.map((n) => [n.node_id, n]));
    const category = (n) => n.category || (n.status === 'LANDED' ? 'landed' : n.status === 'DIRECT' ? 'direct'
      : n.status === 'ANCHOR' ? 'anchor' : n.status === 'ASSUMED' ? 'assumed'
      : n.targeted === 'yes' ? 'open_targeted' : 'open_untargeted');
    const ids = (v, n) => String(v || '').split(';').filter((d) => d && d !== n.node_id && byId.has(d));
    // deps holds every edge (depends_on, ordering-only edges among them, and routes); soft = ordering-only or route.
    const deps = new Map(nodes.map((n) => [n.node_id, [...new Set([...ids(n.deps, n), ...ids(n.routes, n)])]]));
    const soft = new Map(nodes.map((n) => [n.node_id, new Set([...ids(n.order, n), ...ids(n.routes, n)])]));
    const users = new Map(nodes.map((n) => [n.node_id, []]));
    deps.forEach((ds, id) => ds.forEach((d) => users.get(d).push(id)));
    // Topological order; any node on a cycle goes last.
    const indeg = new Map(nodes.map((n) => [n.node_id, deps.get(n.node_id).length]));
    const order = nodes.filter((n) => indeg.get(n.node_id) === 0).map((n) => n.node_id);
    for (let i = 0; i < order.length; i++) {
      for (const u of users.get(order[i])) {
        indeg.set(u, indeg.get(u) - 1);
        if (indeg.get(u) === 0) order.push(u);
      }
    }
    const placed = new Set(order);
    nodes.forEach((n) => { if (!placed.has(n.node_id)) order.push(n.node_id); });
    const depth = new Map(), below = new Map();
    for (const id of order) {
      let dp = 0;
      const all = new Set();
      for (const p of deps.get(id)) {
        dp = Math.max(dp, (depth.get(p) || 0) + 1);
        all.add(p);
        const pb = below.get(p);
        if (pb) pb.forEach((x) => all.add(x));
      }
      depth.set(id, dp);
      below.set(id, all);
    }
    const above = new Map(nodes.map((n) => [n.node_id, 0]));
    below.forEach((all) => all.forEach((x) => above.set(x, above.get(x) + 1)));
    const cat = new Map(nodes.map((n) => [n.node_id, category(n)]));
    const notDone = new Set(nodes.filter(n => n.done ? n.done !== 'yes' : !['landed', 'direct'].includes(cat.get(n.node_id))).map(n => n.node_id));
    const list = (xs) => xs.slice(0, 3).join(', ') + (xs.length > 3 ? ' and ' + (xs.length - 3) + ' more' : '');
    const waiting = (n, ready) => {
      const id = n.node_id;
      if (!notDone.has(id) || ready === 'yes') return '';
      const parts = [];
      if (cat.get(id) === 'open_untargeted') parts.push('a Lean target');
      const missing = [...new Set([...String(n.deps || '').split(';'), ...String(n.routes || '').split(';')].filter(x => x && !byId.has(x)))];
      if (missing.length) parts.push('unresolved input: ' + list(missing));
      const routes = ids(n.routes, n);
      const unmet = ids(n.deps, n).filter((d) => notDone.has(d));
      if (unmet.length) parts.push(unmet.length + (unmet.length === 1 ? ' node: ' : ' nodes: ') + list(unmet));
      if (routes.length && routes.every((d) => notDone.has(d))) parts.push('one of its routes: ' + list(routes));
      if (!parts.length && n.hold) parts.push(String(n.hold));
      return parts.join('; ');
    };
    return nodes.map((n) => {
      const id = n.node_id;
      let open = 0;
      below.get(id).forEach((x) => { if (notDone.has(x)) open++; });
      const ready = n.ready === 'yes' ? 'yes' : n.ready === 'no' ? 'no' : 'unknown';
      return {
        node_id: id, area: n.area, status: n.status, category: cat.get(id),
        running: n.running === 'yes' ? 'yes' : 'no', title: n.title || '',
        deps: deps.get(id).join(';'), soft: [...soft.get(id)].join(';'), depth: depth.get(id),
        ready, waiting: waiting(n, ready),
        uses: deps.get(id).length, rests_on: below.get(id).size, rests_on_open: open,
        used_by: users.get(id).length, used_by_all: above.get(id),
      };
    });
  },
});

dash.calc('graph_counts', {
  inputs: ['graph_nodes'],
  title: 'Proof graph legend counts',
  description: 'Number of graph nodes in each state, the number with a worker running on them, the number ready to dispatch (empty when the export has no readiness), and the number of route or ordering-only edges.',
  fn: (nodes) => {
    const ns = Array.isArray(nodes) ? nodes : [];
    const cats = ['landed', 'direct', 'open_targeted', 'open_untargeted', 'anchor', 'assumed'];
    const known = ns.some((n) => n.ready !== 'unknown');
    return [...cats.map((k) => ({category: k, count: ns.filter((n) => n.category === k).length})),
      {category: 'running', count: ns.filter((n) => n.running === 'yes').length},
      {category: 'ready', count: known ? ns.filter((n) => n.ready === 'yes').length : null},
      {category: 'soft', count: ns.reduce((s, n) => s + String(n.soft || '').split(';').filter(Boolean).length, 0)}];
  },
});

(function () {
  const CAT = {
    landed: {label: 'Landed', color: dash.colors[0], done: true},
    direct: {label: 'Direct (Mathlib or standard)', color: dash.colors[1], done: true},
    open_targeted: {label: 'Open, with a Lean target', color: dash.colors[2], done: false},
    open_untargeted: {label: 'Open, no Lean target yet', color: 'var(--cds-chart-muted)', done: false},
    anchor: {label: 'Anchor theorem', color: 'var(--color-bad)', done: false},
    assumed: {label: 'Assumed', color: 'var(--color-fg-muted)', done: false},
  };
  const DOWN_COLOR = dash.colors[3] || 'var(--color-warn)';
  const READY_COLOR = 'var(--color-ok)';
  // World geometry of the layout.
  const CAP = 14, ROW = 9, SUB = 9, GAP = 8, PADTOP = 18, PADBOT = 6, R = 3.2, MARGIN = 12;
  const reduced = () => !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: no-preference)').matches);
  const G = {area: '', sel: null};

  const orderAreas = (areas) => [...new Set(areas)];

  // Legend swatches: filled for done, ring for not done.
  document.querySelectorAll('.pc-gsw').forEach((s) => {
    const c = CAT[s.dataset.cat];
    if (c) {
      s.style.borderColor = c.color;
      s.style.background = c.done ? c.color : 'transparent';
      if (s.dataset.cat === 'anchor') s.style.transform = 'rotate(45deg) scale(.85)';
      if (s.dataset.cat === 'assumed') s.style.borderRadius = '1px';
    } else if (s.dataset.cat === 'running') {
      s.style.borderColor = 'var(--color-fg)';
    }
  });

  // Controls outside the drawing only listen, and set `hidden` on the not-found note.
  const notFound = (on) => document.querySelectorAll('#graph-notfound').forEach((p) => { p.hidden = !on; });
  document.querySelectorAll('#graph-search').forEach((inp) => {
    const go = () => {
      const q = inp.value.trim();
      if (!q) { notFound(false); return; }
      notFound(!(G.find && G.find(q)));
    };
    inp.addEventListener('change', go);
    inp.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); go(); } });
    inp.addEventListener('input', () => { if (!inp.value.trim()) notFound(false); });
  });
  document.querySelectorAll('#graph-zoom-in').forEach((b) => b.addEventListener('click', () => G.zoomBy && G.zoomBy(1.6)));
  document.querySelectorAll('#graph-zoom-out').forEach((b) => b.addEventListener('click', () => G.zoomBy && G.zoomBy(1 / 1.6)));
  document.querySelectorAll('#graph-fit').forEach((b) => b.addEventListener('click', () => G.fit && G.fit()));

  dash.draw('gcount', (el) => {
    const d = dash.data('graph_counts');
    if (d.status !== 'loading') el.classList.remove('dash-skeleton');
    if (d.status !== 'ok' || !Array.isArray(d.data)) { el.textContent = '—'; return; }
    const key = decodeURIComponent(String(el.dataset.where || '').split('=')[1] || '');
    const r = d.data.find((x) => x.category === key);
    el.textContent = r && r.count != null ? d3.format(',')(r.count) : '—';
  });

  dash.draw('graph-area', (sel) => {
    const d = dash.data('graph_nodes');
    const areas = d.status === 'ok' && Array.isArray(d.data) ? orderAreas([...new Set(d.data.map((n) => n.area))]) : [];
    sel.replaceChildren(new Option('All areas', ''), ...areas.map((a) => new Option(a, a)));
    sel.value = areas.includes(G.area) ? G.area : '';
    sel.onchange = () => { if (G.setArea) G.setArea(sel.value); };
  });

  dash.draw('graph-ids', (dl) => {
    const d = dash.data('graph_nodes');
    const rows = d.status === 'ok' && Array.isArray(d.data) ? d.data : [];
    dl.replaceChildren(...rows.map((n) => { const o = document.createElement('option'); o.value = n.node_id; return o; }));
  });

  function layout(rows) {
    const areas = orderAreas([...new Set(rows.map((n) => n.area))]);
    const nodes = rows.map((r) => ({...r, x: 0, y: 0, band: 0}));
    const byId = new Map(nodes.map((n) => [n.node_id, n]));
    nodes.forEach((n) => {
      n.dep = String(n.deps || '').split(';').filter((d) => byId.has(d)).map((d) => byId.get(d)); n.users = [];
      n.softSet = new Set(String(n.soft || '').split(';').filter(Boolean));
    });
    nodes.forEach((n) => n.dep.forEach((p) => p.users.push(n)));
    const maxD = d3.max(nodes, (n) => n.depth) || 0;
    // cols[area][depth] = nodes
    const cols = new Map(areas.map((a) => [a, Array.from({length: maxD + 1}, () => [])]));
    nodes.forEach((n) => cols.get(n.area)[n.depth].push(n));
    const subs = Array.from({length: maxD + 1}, (_, d) => d3.max(areas, (a) => Math.ceil(cols.get(a)[d].length / CAP)) || 1);
    const x0 = [];
    let acc = MARGIN;
    subs.forEach((s, d) => { x0[d] = acc; acc += s * SUB + GAP; });
    const width = acc + MARGIN;
    const bands = [];
    let y = 0;
    areas.forEach((a, i) => {
      const rowsN = d3.max(cols.get(a), (c) => (c.length ? Math.ceil(c.length / Math.ceil(c.length / CAP)) : 0)) || 1;
      const h = PADTOP + rowsN * ROW + PADBOT;
      bands.push({area: a, y0: y, y1: y + h, i});
      y += h;
    });
    const bandOf = new Map(bands.map((b) => [b.area, b]));
    for (let d = 0; d <= maxD; d++) {
      areas.forEach((a) => {
        const col = cols.get(a)[d];
        if (!col.length) return;
        const b = bandOf.get(a);
        const bary = (n) => (n.dep.length ? d3.mean(n.dep, (p) => p.y) : null);
        const keyed = col.map((n) => ({n, k: bary(n)}));
        keyed.sort((p, q) => (p.k === null) - (q.k === null) || (p.k ?? 0) - (q.k ?? 0) || (p.n.node_id < q.n.node_id ? -1 : 1));
        const ns = Math.ceil(col.length / CAP);
        keyed.forEach(({n}, k) => {
          n.x = x0[d] + (k % ns) * SUB + SUB / 2;
          n.y = b.y0 + PADTOP + Math.floor(k / ns) * ROW + ROW / 2;
          n.band = b.i;
        });
      });
    }
    const edges = [];
    nodes.forEach((u) => u.dep.forEach((p) => edges.push({p, u, soft: u.softSet.has(p.node_id)})));
    return {nodes, byId, edges, bands, width, height: y, quad: d3.quadtree(nodes, (n) => n.x, (n) => n.y)};
  }

  function chain(n, key) {
    const out = new Set();
    const stack = [n];
    while (stack.length) {
      const m = stack.pop();
      for (const x of m[key]) if (!out.has(x)) { out.add(x); stack.push(x); }
    }
    return out;
  }

  function resolveColors(st) {
    const get = (v) => { st.probe.style.color = ''; st.probe.style.color = v; return getComputedStyle(st.probe).color; };
    const c = {
      bg: get('var(--color-bg)'), panel: get('var(--color-panel)'), fg: get('var(--color-fg)'),
      muted: get('var(--cds-text-secondary)'), edge: get('var(--cds-chart-axis)'), down: get(DOWN_COLOR),
      ready: get(READY_COLOR), cat: {},
    };
    Object.keys(CAT).forEach((k) => { c.cat[k] = get(CAT[k].color); });
    st.colors = c;
  }

  function paint(st) {
    const {ctx, W, H, dpr, t, L, colors: c} = st;
    if (!L || !c) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = c.bg;
    ctx.fillRect(0, 0, W, H);
    L.bands.forEach((b) => {
      if (b.i % 2) return;
      ctx.fillStyle = c.panel;
      ctx.fillRect(0, t.applyY(b.y0), W, t.applyY(b.y1) - t.applyY(b.y0));
    });
    const sel = G.sel && L.byId.get(G.sel);
    const up = sel ? chain(sel, 'dep') : null;
    const down = sel ? chain(sel, 'users') : null;
    const inArea = (n) => !G.area || n.area === G.area;
    const lit = (n) => !sel || n === sel || up.has(n) || down.has(n);
    ctx.save();
    ctx.translate(t.x, t.y);
    ctx.scale(t.k, t.k);
    const curve = (e) => {
      const mx = (e.p.x + e.u.x) / 2;
      ctx.moveTo(e.p.x, e.p.y);
      ctx.bezierCurveTo(mx, e.p.y, mx, e.u.y, e.u.x, e.u.y);
    };
    // Stroke the edges passing `keep`: solid ones, then route and ordering-only ones dashed and lighter.
    const strokeEdges = (keep, alpha) => {
      [false, true].forEach((soft) => {
        ctx.globalAlpha = soft ? alpha * 0.7 : alpha;
        ctx.setLineDash(soft ? [3 / t.k, 2.5 / t.k] : []);
        ctx.beginPath();
        L.edges.forEach((e) => { if (e.soft === soft && keep(e)) curve(e); });
        ctx.stroke();
      });
      ctx.setLineDash([]);
    };
    // Faint base edges.
    ctx.lineWidth = 0.8 / t.k;
    ctx.strokeStyle = c.edge;
    strokeEdges((e) => inArea(e.p) || inArea(e.u), sel ? 0.12 : 0.35);
    if (G.area && !sel) strokeEdges((e) => !inArea(e.p) && !inArea(e.u), 0.05);
    if (sel) {
      ctx.lineWidth = 1.4 / t.k;
      ctx.strokeStyle = c.fg;
      strokeEdges((e) => up.has(e.p) && (e.u === sel || up.has(e.u)), 0.85);
      ctx.strokeStyle = c.down;
      strokeEdges((e) => (e.p === sel || down.has(e.p)) && down.has(e.u), 0.85);
    }
    // Nodes: filled when done, a ring when not.
    const rr = Math.max(R, 1.7 / t.k);
    L.nodes.forEach((n) => {
      ctx.globalAlpha = lit(n) && inArea(n) ? 1 : 0.18;
      const col = c.cat[n.category] || c.muted;
      const hole = L.bands[n.band] && L.bands[n.band].i % 2 ? c.bg : c.panel;
      const done = CAT[n.category] ? CAT[n.category].done : false;
      ctx.fillStyle = col;
      if (n.category === 'anchor') {
        const s = rr * 2;
        const dia = (q) => { ctx.beginPath(); ctx.moveTo(n.x, n.y - q); ctx.lineTo(n.x + q, n.y); ctx.lineTo(n.x, n.y + q); ctx.lineTo(n.x - q, n.y); ctx.closePath(); ctx.fill(); };
        dia(s); ctx.fillStyle = hole; dia(s * 0.45);
      } else if (n.category === 'assumed') {
        ctx.fillRect(n.x - rr, n.y - rr, rr * 2, rr * 2);
      } else {
        ctx.beginPath(); ctx.arc(n.x, n.y, rr, 0, 2 * Math.PI); ctx.fill();
        if (!done) { ctx.fillStyle = hole; ctx.beginPath(); ctx.arc(n.x, n.y, rr * 0.48, 0, 2 * Math.PI); ctx.fill(); }
      }
    });
    ctx.restore();
    // Area labels, kept at the left edge while panning.
    ctx.globalAlpha = 1;
    ctx.font = '600 11px ' + (getComputedStyle(st.wrap).fontFamily || 'sans-serif');
    ctx.textBaseline = 'middle';
    L.bands.forEach((b) => {
      const yy = t.applyY(b.y0 + PADTOP / 2);
      if (yy < -10 || yy > H + 10 || t.applyY(b.y1) - t.applyY(b.y0) < 9) return;
      const xx = Math.max(t.applyX(0), 0) + 6;
      ctx.fillStyle = !G.area || G.area === b.area ? c.fg : c.muted;
      ctx.fillText(b.area, xx, yy);
    });
  }

  function paintOverlay(st, now) {
    const {octx: ctx, W, H, dpr, t, L, colors: c} = st;
    if (!L || !c) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.translate(t.x, t.y);
    ctx.scale(t.k, t.k);
    const rr = Math.max(R, 1.7 / t.k);
    const phase = st.anim ? ((now || 0) % 1600) / 1600 : 0.35;
    ctx.strokeStyle = c.fg;
    ctx.lineWidth = 1.3 / t.k;
    L.nodes.forEach((n) => {
      if (n.running !== 'yes' || (G.area && n.area !== G.area)) return;
      ctx.globalAlpha = st.anim ? 1 - phase : 0.9;
      ctx.beginPath(); ctx.arc(n.x, n.y, rr + (2 + 5 * phase) / t.k, 0, 2 * Math.PI); ctx.stroke();
    });
    // Ready to dispatch: a steady ring in the ready colour.
    ctx.globalAlpha = 1;
    ctx.strokeStyle = c.ready;
    ctx.lineWidth = 1.6 / t.k;
    L.nodes.forEach((n) => {
      if (n.ready !== 'yes' || (G.area && n.area !== G.area)) return;
      ctx.beginPath(); ctx.arc(n.x, n.y, rr + 2.2 / t.k, 0, 2 * Math.PI); ctx.stroke();
    });
    const ring = (n, w) => { ctx.lineWidth = w / t.k; ctx.beginPath(); ctx.arc(n.x, n.y, rr + 3 / t.k, 0, 2 * Math.PI); ctx.stroke(); };
    const sel = G.sel && L.byId.get(G.sel);
    if (sel) { ctx.strokeStyle = c.fg; ring(sel, 2.2); }
    if (st.hover && st.hover !== sel) { ctx.strokeStyle = c.fg; ring(st.hover, 1.2); }
    ctx.restore();
  }

  function loop(st) {
    const tick = (now) => {
      st.raf = null;
      if (!st.alive) return;
      paintOverlay(st, now);
      if (st.anim) st.raf = requestAnimationFrame(tick);
    };
    if (!st.raf) st.raf = requestAnimationFrame(tick);
  }

  function setInfo(st) {
    const L = st.L;
    const n = G.sel && L && L.byId.get(G.sel);
    st.info.replaceChildren();
    if (!n) {
      const p = document.createElement('p'); p.className = 'pc-ginfo-hint';
      p.textContent = 'Click or tap a node to show its statement and Lean target, and to light up the nodes it rests on (dark lines) and the nodes that use it (colored lines).';
      st.info.appendChild(p);
      return;
    }
    const where = 'node_id=' + encodeURIComponent(n.node_id);
    const mk = (tag, field, text, cls) => {
      const e = document.createElement(tag);
      if (cls) e.className = cls;
      e.textContent = text;
      if (field) { e.dataset.source = 'graph_nodes'; e.dataset.field = field; e.dataset.where = where; }
      return e;
    };
    const head = document.createElement('div'); head.className = 'pc-ginfo-head';
    head.append(mk('span', 'node_id', n.node_id, 'pc-task'));
    const clear = document.createElement('button'); clear.type = 'button'; clear.className = 'pc-btn pc-gclear'; clear.textContent = 'Close';
    clear.setAttribute('aria-label', 'Close node details (Escape)');
    clear.addEventListener('click', () => G.select(null));
    head.append(clear);
    const title = mk('p', 'title', n.title, 'pc-ginfo-title');
    const meta = document.createElement('p'); meta.className = 'pc-ginfo-meta';
    meta.append(mk('span', 'category', (CAT[n.category] || {label: n.status}).label), document.createTextNode(' · '),
      mk('span', 'area', n.area));
    if (n.running === 'yes') meta.append(document.createTextNode(' · '), mk('span', 'running', 'Worker running'));
    const rd = readyText(n);
    if (rd) meta.append(document.createTextNode(' · '), mk('span', n.ready === 'unknown' ? null : n.ready === 'yes' ? 'ready' : 'waiting', rd));
    const nums = document.createElement('p'); nums.className = 'pc-ginfo-meta';
    nums.append(document.createTextNode('Rests on '), mk('b', 'rests_on', d3.format(',')(n.rests_on)),
      document.createTextNode(' nodes, '), mk('b', 'rests_on_open', d3.format(',')(n.rests_on_open)),
      document.createTextNode(' of them not done; used by '), mk('b', 'used_by_all', d3.format(',')(n.used_by_all)),
      document.createTextNode(' nodes.'));
    st.info.append(head, title, meta, nums);
    addStatement(st, n);
  }

  // The node's statement from the `statements` dataset: rendered LaTeX, the hypotheses and conclusion in words,
  // and the Lean target. A helper with no source lines of its own shows the statement of the node it is part of.
  function addStatement(st, n) {
    const box = document.createElement('div'); box.className = 'pc-stmt-box';
    const say = (text) => { const p = document.createElement('p'); p.className = 'pc-ginfo-hint'; p.textContent = text; box.append(p); };
    st.info.append(box);
    const d = dash.data('statements');
    if (d.status === 'loading') { say('Loading the statement…'); return; }
    if (d.status !== 'ok' || !Array.isArray(d.data) || !d.data.length) {
      say(d.status === 'error' ? "The node statements couldn't be loaded." : 'Node statements are not available.');
      return;
    }
    if (!st.stmt || st.stmt.data !== d.data) {
      st.stmt = {data: d.data, map: new Map(d.data.map((r) => [r.node_id, r])), macros: window.pcStatement ? window.pcStatement.macrosOf(d) : {}};
    }
    const map = st.stmt.map;
    const row = map.get(n.node_id);
    if (!row) { say('No statement is recorded for this node.'); return; }
    const mk = (tag, r, field, text, cls) => {
      const e = document.createElement(tag);
      if (cls) e.className = cls;
      if (text != null) e.textContent = text;
      if (field) { e.dataset.source = 'statements'; e.dataset.field = field; e.dataset.where = 'node_id=' + encodeURIComponent(r.node_id); }
      return e;
    };
    const h = (text) => mk('h3', null, null, text, 'pc-ginfo-h');
    let r = row;
    for (let hops = 0; !r.tex && r.tex_from && map.has(r.tex_from) && hops < 8; hops++) r = map.get(r.tex_from);
    box.append(h('Statement'));
    if (r !== row) {
      const p = mk('p', null, null, null, 'pc-ginfo-hint');
      p.append(document.createTextNode('A step with no source lines of its own. Shown: the statement of '),
        mk('span', r, 'node_id', r.node_id, 'pc-task'), document.createTextNode(', which it is part of.'));
      box.append(p);
    }
    if (r.tex) {
      const math = mk('div', r, 'tex', null, 'pc-stmt');
      if (window.pcStatement) window.pcStatement.render(r.tex, math, st.stmt.macros);
      else math.textContent = r.tex;
      box.append(math);
    } else if (!row.hypotheses && !row.conclusion) {
      say('No source statement is recorded for this node.');
    }
    if (r.source) {
      const src = mk('p', null, null, 'Source: ', 'pc-ginfo-src');
      src.append(mk('span', r, 'source', r.source, 'pc-task'));
      box.append(src);
    }
    const dl = document.createElement('dl'); dl.className = 'pc-stmt-dl';
    [['hypotheses', 'Hypotheses'], ['quantifiers', 'Quantifiers'], ['conclusion', 'Conclusion']].forEach(([f, label]) => {
      if (!row[f]) return;
      dl.append(mk('dt', null, null, label), mk('dd', row, f, row[f]));
    });
    if (dl.childNodes.length) box.append(dl);
    box.append(h('Lean'));
    if (row.lean) {
      const pre = mk('pre', null, null, null, 'pc-lean');
      pre.tabIndex = 0;
      pre.setAttribute('aria-label', 'Lean target of ' + row.node_id);
      pre.append(mk('code', row, 'lean', row.lean));
      box.append(pre);
    } else {
      say('No Lean target yet.');
    }
    if (row.lean_file) {
      const f = mk('p', null, null, 'File: ', 'pc-ginfo-src');
      f.append(mk('span', row, 'lean_file', row.lean_file, 'pc-task'));
      box.append(f);
    }
    if (r.tex) {
      const det = document.createElement('details'); det.className = 'pc-stmt-src';
      const sum = document.createElement('summary'); sum.textContent = 'LaTeX source';
      const pre = mk('pre', null, null, null, 'pc-lean');
      pre.append(mk('code', r, 'tex', r.tex));
      det.append(sum, pre);
      box.append(det);
    }
  }

  // Readiness in words; '' for a done node.
  function readyText(n) {
    if (!CAT[n.category] || CAT[n.category].done) return '';
    if (n.ready === 'yes') return 'Ready to dispatch';
    if (n.ready === 'unknown') return 'Readiness not in this export';
    return n.waiting ? 'Waiting on ' + n.waiting : 'Not ready';
  }

  function showTip(st, n, mx, my) {
    const tip = st.tip;
    if (!n) { tip.style.opacity = 0; return; }
    tip.replaceChildren();
    const b = document.createElement('b'); b.textContent = n.node_id; b.className = 'pc-gtip-id';
    const ti = document.createElement('div'); ti.className = 'pc-gtip-title'; ti.textContent = n.title;
    const s = document.createElement('div'); s.className = 'pc-tip-k';
    s.textContent = (CAT[n.category] || {label: n.status}).label + ' · ' + n.area + (n.running === 'yes' ? ' · worker running' : '');
    tip.append(b, ti, s);
    const rd = readyText(n);
    if (rd) { const w = document.createElement('div'); w.className = 'pc-tip-k'; w.textContent = rd; tip.append(w); }
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    const tx = Math.min(Math.max(0, mx + 12), st.W - tw);
    const ty = my + 14 + th > st.H ? Math.max(0, my - th - 10) : my + 14;
    tip.style.left = tx + 'px'; tip.style.top = ty + 'px'; tip.style.opacity = 1;
  }

  dash.draw('graph', {
    mount: (el) => {
      const wrap = document.createElement('div'); wrap.className = 'pc-gwrap';
      const canvas = document.createElement('canvas'); canvas.id = 'graph-canvas';
      canvas.setAttribute('role', 'img');
      canvas.setAttribute('aria-label', 'Proof graph: nodes in one band per area, foundations on the left and the anchor theorems on the right; filled dots are done, rings are open, an outer ring marks a node ready to dispatch; dashed edges are routes or ordering-only.');
      const over = document.createElement('canvas'); over.className = 'pc-gover'; over.setAttribute('aria-hidden', 'true');
      const tip = document.createElement('div'); tip.className = 'pc-tip pc-gtip'; tip.style.opacity = 0;
      const probe = document.createElement('span'); probe.className = 'pc-gprobe'; probe.setAttribute('aria-hidden', 'true');
      wrap.append(canvas, over, tip, probe);
      const msg = document.createElement('p'); msg.className = 'pc-fail'; msg.hidden = true;
      const info = document.createElement('div'); info.className = 'pc-ginfo'; info.setAttribute('aria-live', 'polite');
      el.append(wrap, msg, info);
      const st = {el, wrap, canvas, over, tip, probe, msg, info, ctx: canvas.getContext('2d'), octx: over.getContext('2d'),
        t: d3.zoomIdentity, W: 0, H: 0, dpr: 1, L: null, alive: true, moved: false, engaged: false, hover: null, raf: null, anim: false};
      const zoom = d3.zoom()
        .filter((ev) => (ev.type === 'wheel' ? (ev.ctrlKey || ev.metaKey || st.engaged) : !ev.button))
        .on('zoom', (ev) => {
          st.t = ev.transform;
          if (ev.sourceEvent) st.moved = true;
          paint(st); paintOverlay(st, performance.now());
        });
      st.zoom = zoom;
      d3.select(canvas).call(zoom).on('dblclick.zoom', null);
      const toWorld = (ev) => { const [mx, my] = d3.pointer(ev, canvas); const [x, y] = st.t.invert([mx, my]); return {mx, my, x, y}; };
      const pick = (ev) => {
        if (!st.L) return {p: null};
        const p = toWorld(ev);
        return {p, n: st.L.quad.find(p.x, p.y, Math.max(R * 1.6, 10 / st.t.k)) || null};
      };
      canvas.addEventListener('pointerdown', () => { st.engaged = true; });
      wrap.addEventListener('pointerleave', () => { st.engaged = false; st.hover = null; showTip(st, null); paintOverlay(st, performance.now()); });
      canvas.addEventListener('pointermove', (ev) => {
        const {p, n} = pick(ev);
        if (!p) return;
        if (n !== st.hover) { st.hover = n; paintOverlay(st, performance.now()); }
        canvas.style.cursor = n ? 'pointer' : 'grab';
        showTip(st, n, p.mx, p.my);
      });
      canvas.addEventListener('click', (ev) => {
        const {n} = pick(ev);
        G.select(n ? (G.sel === n.node_id ? null : n.node_id) : null);
        // On a narrow pane the details sit below the graph: bring their top into view.
        if (G.sel && st.info.getBoundingClientRect().top > window.innerHeight - 60) {
          st.info.scrollIntoView({block: 'start', behavior: reduced() ? 'auto' : 'smooth'});
        }
      });
      st.onKey = (ev) => { if (ev.key === 'Escape' && G.sel && G.select) G.select(null); };
      document.addEventListener('keydown', st.onKey);
      const fitT = () => {
        const L = st.L;
        if (!L || !st.W) return d3.zoomIdentity;
        const k = Math.min(st.W / L.width, st.H / L.height);
        return d3.zoomIdentity.translate((st.W - k * L.width) / 2, (st.H - k * L.height) / 2).scale(k);
      };
      const go = (tr) => {
        const s = d3.select(canvas);
        (reduced() ? s : s.transition().duration(450)).call(zoom.transform, tr);
      };
      st.fitT = fitT;
      G.select = (id) => {
        G.sel = id;
        setInfo(st); paint(st); paintOverlay(st, performance.now());
      };
      G.find = (q) => {
        if (!st.L) return false;
        const lq = q.toLowerCase();
        const ns = st.L.nodes;
        const n = st.L.byId.get(q) || ns.find((m) => m.node_id.toLowerCase() === lq)
          || ns.find((m) => m.node_id.toLowerCase().startsWith(lq)) || ns.find((m) => m.node_id.toLowerCase().includes(lq));
        if (!n) return false;
        if (G.area && n.area !== G.area) { G.area = ''; dash.draw('graph-area'); }
        G.select(n.node_id);
        const k = Math.max(st.t.k, 2.5);
        st.moved = true;
        go(d3.zoomIdentity.translate(st.W / 2 - k * n.x, st.H / 2 - k * n.y).scale(k));
        return true;
      };
      G.zoomBy = (f) => { st.moved = true; const s = d3.select(canvas); (reduced() ? s : s.transition().duration(250)).call(zoom.scaleBy, f); };
      G.fit = () => { st.moved = false; go(fitT()); };
      G.setArea = (a) => {
        G.area = a || '';
        const b = st.L && st.L.bands.find((x) => x.area === G.area);
        paint(st); paintOverlay(st, performance.now());
        if (!b) { G.fit(); return; }
        const pad = 8;
        const k = Math.min(st.W / st.L.width, st.H / (b.y1 - b.y0 + 2 * pad));
        st.moved = true;
        go(d3.zoomIdentity.translate((st.W - k * st.L.width) / 2, st.H / 2 - k * (b.y0 + b.y1) / 2).scale(k));
      };
      const retheme = () => { if (!st.alive) return; resolveColors(st); paint(st); paintOverlay(st, performance.now()); };
      st.mo = new MutationObserver(retheme);
      st.mo.observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme', 'class', 'style']});
      st.mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
      if (st.mq && st.mq.addEventListener) st.mq.addEventListener('change', retheme);
      st.retheme = retheme;
      setInfo(st);
      return st;
    },
    update: (el, st) => {
      const d = dash.data('graph_nodes');
      if (d.status !== 'loading') el.classList.remove('dash-skeleton');
      st.msg.hidden = d.status !== 'error';
      st.msg.textContent = d.status === 'error' ? "The status export couldn't be loaded." : '';
      if (d.status !== 'ok' || !Array.isArray(d.data) || !d.data.length) return;
      st.L = layout(d.data);
      if (G.sel && !st.L.byId.has(G.sel)) G.sel = null;
      const W = Math.max(240, st.wrap.clientWidth);
      const H = Math.round(Math.min(640, Math.max(380, W * 0.75)));
      st.dpr = window.devicePixelRatio || 1;
      if (W !== st.W || H !== st.H) {
        st.W = W; st.H = H;
        st.wrap.style.height = H + 'px';
        [st.canvas, st.over].forEach((c) => {
          c.width = Math.round(W * st.dpr); c.height = Math.round(H * st.dpr);
          c.style.width = W + 'px'; c.style.height = H + 'px';
        });
      }
      const f = st.fitT();
      st.zoom.scaleExtent([f.k * 0.6, 8]).extent([[0, 0], [W, H]]);
      if (!st.moved) d3.select(st.canvas).call(st.zoom.transform, f);
      resolveColors(st);
      paint(st);
      st.anim = !reduced() && st.L.nodes.some((n) => n.running === 'yes');
      if (st.anim) loop(st); else paintOverlay(st, 0);
      setInfo(st);
    },
    unmount: (el, st) => {
      if (!st) return;
      st.alive = false;
      if (st.raf) cancelAnimationFrame(st.raf);
      if (st.mo) st.mo.disconnect();
      if (st.onKey) document.removeEventListener('keydown', st.onKey);
      if (st.mq && st.mq.removeEventListener) st.mq.removeEventListener('change', st.retheme);
      d3.select(st.canvas).on('.zoom', null);
      G.select = G.find = G.zoomBy = G.fit = G.setArea = null;
    },
  });
})();
