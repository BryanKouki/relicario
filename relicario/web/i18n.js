'use strict';
// Idiomas. A interface é escrita em português; quando outro idioma está escolhido, cada texto é trocado
// no momento em que aparece na tela (textos, placeholders, títulos, avisos e mensagens do servidor).
// Para um idioma novo: um dicionário em i18n-<código>.js e uma linha em LANGS.
const LANGS = { pt: 'Português', en: 'English', es: 'Español' };
const LANG = (() => {
  const saved = localStorage.getItem('lang');
  if (LANGS[saved]) return saved;
  const nav = (navigator.language || 'pt').slice(0, 2);
  return LANGS[nav] ? nav : 'pt';
})();
const LOCALE = { pt: 'pt-BR', en: 'en-US', es: 'es-ES' }[LANG];
document.documentElement.lang = LOCALE;
const I18N = { pt: { words: {}, nouns: {}, patterns: [] } };  // os dicionários se registram aqui
const I18N_MISS = new Set();  // textos sem tradução (para quem for traduzir)
const I18N_DONE = new Set();  // textos que já são tradução: não traduz de novo nem conta como faltando

function trCore(t) {
  const d = I18N[LANG];
  if (!d || I18N_DONE.has(t)) return null;
  if (Object.hasOwn(d.words, t)) return d.words[t];
  for (const [re, rep] of d.patterns) {
    const m = t.match(re);
    if (m) return typeof rep === 'function' ? rep(...m) : rep.replace(/\$(\d)/g, (_, i) => trCore(m[i]) ?? m[i]);
  }
  const num = t.match(/^([\d.,]+) (.+)$/);  // "12 fotos", "3 itens"
  if (num && Object.hasOwn(d.nouns, num[2])) return `${num[1]} ${d.nouns[num[2]]}`;
  if (t.includes(' · ')) {  // "56 fotos · 1 vídeo"
    const parts = t.split(' · ');
    const out = parts.map(p => trCore(p));
    if (out.some(x => x != null)) return out.map((x, i) => x ?? parts[i]).join(' · ');
  }
  if (/[a-zà-ú]{3}/i.test(t)) I18N_MISS.add(t);
  return null;
}

function tr(s) {
  if (LANG === 'pt' || !s || !/[A-Za-zÀ-ú]/.test(s)) return s;
  const m = s.match(/^(\s*)([\s\S]*?)(\s*)$/);
  const out = trCore(m[2].replace(/\s+/g, ' '));  // quebras de linha do código contam como um espaço
  if (out == null) return s;
  I18N_DONE.add(out);
  return m[1] + out + m[3];
}

(() => {
  if (LANG === 'pt') return;
  const ATTRS = ['placeholder', 'title', 'aria-label'];
  const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'CODE']);
  const text = n => {
    if (SKIP.has(n.parentNode?.nodeName)) return;  // código de <script>/<style> não é texto da tela
    const v = tr(n.nodeValue);
    if (v !== n.nodeValue) n.nodeValue = v;
  };
  const elem = el => {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v) { const t = tr(v); if (t !== v) el.setAttribute(a, t); }
    }
  };
  const walk = root => {
    if (root.nodeType === 3) return text(root);
    if (root.nodeType !== 1 || root.closest('[data-notr]')) return;
    elem(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      // dentro de <textarea>/<code> o texto não é traduzido (text() confere o pai), mas o placeholder sim
      acceptNode: n => (n.nodeType === 1 && n.hasAttribute('data-notr')) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    while (w.nextNode()) w.currentNode.nodeType === 3 ? text(w.currentNode) : elem(w.currentNode);
  };
  new MutationObserver(ms => ms.forEach(m => {
    if (m.type === 'characterData') return text(m.target);
    if (m.type === 'attributes') return elem(m.target);
    m.addedNodes.forEach(walk);
  })).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  document.addEventListener('DOMContentLoaded', () => { walk(document.body); document.title = tr(document.title); });
})();
