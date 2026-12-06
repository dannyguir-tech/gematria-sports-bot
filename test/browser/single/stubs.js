// Shared GM_* stubs for the userscript in a plain page. window.__gm keeps storage, notifications, requests, opens.
window.__gm = {store: new Map(), notes: [], xhr: [], opened: [], clip: null};
const G = window.__gm;
Object.assign(window, {
  GM_getValue: (k, d) => G.store.has(k) ? JSON.parse(JSON.stringify(G.store.get(k))) : d,
  GM_setValue: (k, v) => G.store.set(k, JSON.parse(JSON.stringify(v ?? null))), GM_deleteValue: k => G.store.delete(k), GM_listValues: () => [...G.store.keys()],
  GM_addValueChangeListener: () => {}, GM_setClipboard: t => { G.clip = t; }, GM_notification: o => { G.notes.push(o.title + ' | ' + o.text); }, GM_openInTab: u => G.opened.push(u),
  GM_info: {script: {version: 'test'}}, unsafeWindow: window,
  GM_xmlhttpRequest: o => { G.xhr.push({url: o.url, data: o.data || null}); const r = (window.__xhrReply || (() => null))(o); setTimeout(() => r ? o.onload && o.onload({status: 200, responseText: JSON.stringify(r)}) : o.onload && o.onload({status: 404, responseText: 'null'}), 5); },
});
window.open = (u) => { G.opened.push(u); return null; };
class FakeWS extends EventTarget { constructor(url) { super(); this.url = url; (window.__ws = window.__ws || []).push(this); setTimeout(() => this.dispatchEvent(new Event('open')), 1); } send() {} close() {} }
window.WebSocket = FakeWS;
