// Node statements: the `statements` dataset (one row per graph node: source LaTeX, hypotheses and conclusion
// in words, Lean target) and a renderer that turns a statement's LaTeX into DOM. Text runs become text nodes;
// math runs go through Temml (MathML built with createElementNS, trust off); without Temml the math source is
// shown as code. Nothing is ever parsed as HTML.

dash.loader('statements', {
  description: 'Takes the node statement rows of the export as they are, and keeps the script, input and TeX macro notes beside them.',
  fn: ({answer}) => {
    const rows = Array.isArray(answer && answer.rows) ? answer.rows : [];
    const columns = [];
    for (const r of rows) for (const k of Object.keys(r)) if (!columns.includes(k)) columns.push(k);
    return {data: rows, columns, meta: Array.isArray(answer && answer.meta) ? answer.meta : []};
  },
});

window.pcStatement = (function () {
  const MATH_ENV = {equation: '', 'equation*': '', displaymath: '', align: 'aligned', 'align*': 'aligned',
    gather: 'gathered', 'gather*': 'gathered', multline: 'gathered', 'multline*': 'gathered',
    flalign: 'aligned', 'flalign*': 'aligned', alignat: 'aligned', 'alignat*': 'aligned'};
  const THM_NAMES = {theorem: 'Theorem', proposition: 'Proposition', lemma: 'Lemma', corollary: 'Corollary',
    definition: 'Definition', assumption: 'Assumption', claim: 'Claim', remark: 'Remark'};
  const THM = /\\begin\{(theorem|proposition|lemma|corollary|definition|assumption|claim|remark)\}(\[[^\]]*\])?/g;

  // Split LaTeX into text and math runs ({k: 't' | 'i' | 'd', s}).
  function split(tex) {
    const out = [];
    let i = 0, buf = '';
    const push = (k, s) => { if (buf) { out.push({k: 't', s: buf}); buf = ''; } out.push({k, s}); };
    const pairs = [['$$', '$$', 'd'], ['\\[', '\\]', 'd'], ['\\(', '\\)', 'i'], ['$', '$', 'i']];
    while (i < tex.length) {
      if (tex[i] === '\\' && tex[i + 1] === '$') { buf += '$'; i += 2; continue; }
      if (tex.startsWith('\\begin{', i)) {
        const close = tex.indexOf('}', i + 7);
        const env = close > 0 ? tex.slice(i + 7, close) : '';
        if (Object.prototype.hasOwnProperty.call(MATH_ENV, env)) {
          const endTag = '\\end{' + env + '}';
          const e = tex.indexOf(endTag, close);
          if (e > 0) {
            let body = tex.slice(close + 1, e);
            if (env.startsWith('alignat')) body = body.replace(/^\s*\{\d+\}/, '');
            const w = MATH_ENV[env];
            push('d', w ? '\\begin{' + w + '}' + body + '\\end{' + w + '}' : body);
            i = e + endTag.length;
            continue;
          }
        }
      }
      let hit = false;
      for (const [o, cl, k] of pairs) {
        if (!tex.startsWith(o, i)) continue;
        let j = i + o.length;
        while (j < tex.length && !(tex.startsWith(cl, j) && tex[j - 1] !== '\\')) j++;
        if (j >= tex.length) break;
        push(k, tex.slice(i + o.length, j));
        i = j + cl.length;
        hit = true;
        break;
      }
      if (hit) continue;
      buf += tex[i];
      i++;
    }
    if (buf) out.push({k: 't', s: buf});
    return out;
  }

  // Text-mode cleanup: theorem headers, items, references, simple font commands, quotes and dashes.
  function text(s, macros) {
    Object.keys(macros).forEach((name) => {
      const body = macros[name];
      if (!/^\\[A-Za-z]+$/.test(name) || !body.includes('#1') || !/\\nolinkurl|\\cite|~|\\text/.test(body)) return;
      s = s.replace(new RegExp('\\' + name + '\\{([^{}]*)\\}', 'g'), (_, x) => body.replace(/#1/g, x));
    });
    s = s.replace(THM, (_, env, opt) => '\n\n' + THM_NAMES[env] + (opt ? ' (' + opt.slice(1, -1) + ')' : '') + '. ')
      .replace(/\\end\{(theorem|proposition|lemma|corollary|definition|assumption|claim|remark|enumerate|itemize|description)\}/g, '\n\n')
      .replace(/\\begin\{(enumerate|itemize|description)\}(\[[^\]]*\])?/g, '\n\n')
      .replace(/\\item\s*\[([^\]]*)\]\s*/g, '\n\n$1 ').replace(/\\item\b\s*/g, '\n\n• ')
      .replace(/\\label\{[^}]*\}/g, '')
      .replace(/\\eqref\{([^}]*)\}/g, '($1)').replace(/\\(?:c?ref|autoref)\{([^}]*)\}/g, '$1')
      .replace(/\\cite(\[[^\]]*\])?\{([^}]*)\}/g, (_, o, k) => '[' + k + (o ? ', ' + o.slice(1, -1) : '') + ']')
      .replace(/\\paragraph\{([^}]*)\}/g, '\n\n$1. ')
      .replace(/\\(?:emph|textbf|textit|texttt|textrm|textsf|nolinkurl|mbox|text|hbox)\{([^{}]*)\}/g, '$1')
      .replace(/\\(?:noindent|medskip|smallskip|bigskip|par|qquad|quad)\b/g, ' ')
      .replace(/\\\\/g, '\n\n').replace(/\\,/g, ' ').replace(/~/g, ' ')
      .replace(/``/g, '“').replace(/''/g, '”').replace(/---/g, '—').replace(/--/g, '–')
      .replace(/\\([%&#_{}])/g, '$1');
    // A single line break is a space; a blank line starts a new line.
    return s.replace(/[ \t]*\n[ \t]*\n\s*/g, '\u0000').replace(/\s*\n\s*/g, ' ').replace(/\u0000+/g, '\n');
  }

  function render(tex, el, macros) {
    el.replaceChildren();
    const T = window.temml;
    const parts = split(String(tex || ''));
    parts.forEach((part, idx) => {
      if (part.k === 't') {
        let s = text(part.s, macros || {});
        if (idx === 0) s = s.replace(/^\s+/, '');
        if (idx === parts.length - 1) s = s.replace(/\s+$/, '');
        if (part.k === 't' && parts[idx + 1] && parts[idx + 1].k === 'd') s = s.replace(/\n+$/, '');
        if (s) el.append(document.createTextNode(s));
        return;
      }
      const src = part.s.replace(/\\label\{[^}]*\}/g, '').replace(/\\(?:notag|nonumber)\b/g, '').trim();
      const box = document.createElement(part.k === 'd' ? 'div' : 'span');
      box.className = part.k === 'd' ? 'pc-math-d' : 'pc-math-i';
      let ok = false;
      if (T && typeof T.render === 'function') {
        try {
          T.render(src, box, {displayMode: part.k === 'd', throwOnError: false, trust: false, macros: {...(macros || {})}});
          ok = true;
        } catch (e) { ok = false; }
      }
      if (!ok) {
        box.replaceChildren();
        const code = document.createElement('code');
        code.textContent = part.k === 'd' ? src : '$' + src + '$';
        box.append(code);
      }
      el.append(box);
    });
  }

  // The macro map the export put in its notes (label "TeX macros"), or none.
  function macrosOf(d) {
    const m = d && Array.isArray(d.meta) ? d.meta.find((x) => x && x.label === 'TeX macros') : null;
    if (!m) return {};
    try {
      const o = JSON.parse(m.value);
      const out = {};
      Object.keys(o || {}).forEach((k) => { if (typeof o[k] === 'string' && /^\\[A-Za-z]+$/.test(k)) out[k] = o[k]; });
      return out;
    } catch (e) { return {}; }
  }

  return {render, macrosOf};
})();
