// 5.4.1: the Scan tab's alert (🔥 MOVING) is gone. Such coins lost 12% per trade on average, and in the newest test they did no better
// than any other coin on the list (docs/voltrak-roadmap.md, sections 19.8 and 22). Nothing of it may come back by accident: no tag,
// no pop-up, no sound, no Telegram.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const mon = src.slice(src.indexOf('const VTMon = '), src.indexOf('const MON_CSS')), monUI = src.slice(src.indexOf('function monUI('), src.indexOf('const SAFE_HOSTS'));

test('the monitor cannot ring: no pop-up, no sound, no Telegram message, no 🔥 tag', () => {
  assert.ok(mon.length > 20000 && mon.includes('function tick()') && mon.includes('function paperTick('), 'this is the monitor'); assert.ok(monUI.length > 5000 && monUI.includes('mon-card'), 'this is its list');
  // the one line that may name the old switch: it turns it off, so a tab that still runs 5.4.0 stops ringing too
  const off = "  if (get('alertOn', true)) set('alertOn', false);"; assert.equal(mon.split(off).length, 2); const rest = mon.replace(off, '');
  for (const [where, code] of [['monitor', rest], ['list', monUI]]) for (const [what, re] of [['pop-up', /GM_notification|new Notification/], ['sound', /AudioContext|new Audio\b|speechSynthesis/], ['Telegram', /telegram/i], ['alert settings', /alert(On|Sound|Tg|ed|Hour|Max)\b/]]) assert.doesNotMatch(code, re, where + ': ' + what);
  assert.doesNotMatch(src, /MOVING|🔥/);
});

test('the settings have no dead switch: every key in the lists has its field, and the alert’s fields are gone', () => {
  const keys = [...src.matchAll(/for\(const \[k,key,def(?:,min)?\] of \[(.*?)\]\)\{/g)].flatMap(m => [...m[1].matchAll(/\['([a-z-]+)','/g)].map(x => x[1]));
  assert.ok(keys.length >= 15, 'found the lists: ' + keys.length);
  for (const k of keys) assert.ok(src.includes('data-vts="' + k + '"'), k + ' has a field on the page');
  for (const k of ['alert-on', 'alert-sound', 'alert-tg', 'alert-score']) assert.ok(!src.includes(k), k + ' is gone');
  // a minimum score saved before the update still counts for the paper trader
  assert.ok(keys.includes('paper-score')); assert.match(src, /\['paper-score','mon\.alertScore',6,1\]/); assert.match(mon, /get\('alertScore', 6\)/);
});

test('signals still reach the list and the paper trader', () => {
  const s = V.monSignals({ev: {wake: true, score: 7, buyShare: 60}}, {leg: true, holders: 12});
  assert.deepEqual(s, {paper: true, reasons: ['score 7', 'second leg', 'holders fast']});
  assert.deepEqual(V.monSignals({ev: {wake: false, score: 2}}, {called: true}), {paper: false, reasons: ['VolTrak call']}, 'a called coin stays under the Signals filter');
  assert.match(mon, /w\.sig\?\.paper/); assert.match(src, /filter === 'signals' \? !!w\.sig\?\.reasons\?\.length/);
});
