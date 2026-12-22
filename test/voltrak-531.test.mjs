// 5.3.1: the saved list of calls. Loading a long channel's old alerts must never push out newer calls.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const call = n => ({id: 'm' + n, messageAt: 1000 * n, name: 'Coin ' + n}), range = (a, b) => Array.from({length: b - a + 1}, (_, i) => call(a + i)), ids = r => r.list.map(c => +c.id.slice(1));

test('old alerts loaded page by page: the newest calls stay, whatever order they come in', () => {
  let all = V.mergeCalls([], range(91, 100), 30).list;                       // what is on the page when it opens
  for (const [a, b] of [[71, 90], [51, 70], [31, 50], [1, 30]]) all = V.mergeCalls(all, range(a, b), 30).list;
  assert.deepEqual(ids({list: all}), Array.from({length: 30}, (_, i) => 100 - i), 'newest first, 71 to 100');
  const live = V.mergeCalls(all, [call(101)], 30); assert.equal(live.added, 1); assert.deepEqual([ids(live)[0], ids(live).at(-1), live.list.length], [101, 72, 30], 'a new call goes on top, the oldest one drops out');
});

test('it counts what was really added, so nothing is written twice', () => {
  const all = V.mergeCalls([], range(1, 5), 5).list, before = JSON.stringify(all);
  assert.equal(V.mergeCalls(all, range(1, 5), 5).added, 0, 'saved already'); assert.equal(V.mergeCalls(all, [call(0)], 5).added, 0, 'older than everything in a full list');
  assert.equal(V.mergeCalls(all, [call(6), call(6), call(3)], 5).added, 1, 'the same alert twice in one page'); assert.equal(V.mergeCalls(all, [call(0), call(7)], 5).added, 1);
  assert.equal(JSON.stringify(all), before, 'the list it was given is left alone');
});
