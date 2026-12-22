// GM_* stubs with ONE storage shared by every tab (through the Node side), like Tampermonkey's.
(() => {
  const seed = window.__seed || {};
  const store = new Map(Object.entries(seed.store || {})), listeners = new Map();
  const clone = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
  const G = window.__gm = {store, said: [], notes: [], xhr: [], opened: [], clip: null, styles: 0};
  const fire = (k, old, v, remote) => { for (const fn of listeners.get(k) || []) { try { fn(k, old, v, remote); } catch (e) { console.error('listener ' + k, e); } } };
  window.__gmRemote = (k, v, del) => { const old = store.get(k); if (del) store.delete(k); else store.set(k, v); fire(k, old, del ? undefined : v, true); };
  Object.assign(window, {
    GM_getValue: (k, d) => store.has(k) ? clone(store.get(k)) : d,
    GM_setValue: (k, v) => { const old = store.get(k), nv = clone(v ?? null); store.set(k, nv); window.__gmPush(k, nv, false); setTimeout(() => fire(k, old, nv, false), 0); },
    GM_deleteValue: k => { const old = store.get(k); store.delete(k); window.__gmPush(k, null, true); setTimeout(() => fire(k, old, undefined, false), 0); },
    GM_listValues: () => [...store.keys()],
    GM_addValueChangeListener: (k, fn) => { if (!listeners.has(k)) listeners.set(k, []); listeners.get(k).push(fn); },
    GM_setClipboard: t => { G.clip = t; },
    GM_notification: o => { const t = o.title + ' | ' + o.text; G.notes.push(t); window.__gmLog('note', t); },
    GM_openInTab: u => { G.opened.push(u); window.__gmOpen(u); },
    GM_addStyle: css => { G.styles++; const st = document.createElement('style'); st.textContent = css; (document.head || document.documentElement).appendChild(st); return st; },
    GM_info: {script: {version: seed.version || 'test', name: seed.name || 'VolTrak Steroids test'}}, unsafeWindow: window,
    GM_xmlhttpRequest: o => { G.xhr.push({url: o.url, method: o.method, data: o.data || null, headers: o.headers || null}); const r = (window.__xhrReply || (() => null))(o);
      setTimeout(() => { if (r && r.__status) o.onload && o.onload({status: r.__status, responseText: r.body || ''}); else if (r) o.onload && o.onload({status: 200, responseText: JSON.stringify(r)}); else o.onload && o.onload({status: 404, responseText: 'null'}); }, 5); },
  });
  window.open = u => { G.opened.push(u); window.__gmOpen(u); return null; };
  class FakeWS extends EventTarget { constructor(url) { super(); this.url = url; (window.__ws = window.__ws || []).push(this); setTimeout(() => this.dispatchEvent(new Event('open')), 1); } send() {} close() {} }
  window.WebSocket = FakeWS;
  try { window.speechSynthesis.speak = u => { G.said.push(u.text); }; } catch (_) {}
})();
