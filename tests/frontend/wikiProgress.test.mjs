import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const { duration, remaining, pageState } = createRequire(import.meta.url)('../../api/static/progress.js');

test('writes a duration in seconds, then minutes, then hours', () => {
  assert.equal(duration(42_000), '42 s');
  assert.equal(duration(245_000), '4 min 5 s');
  assert.equal(duration(3_900_000), '1 h 5 min');
});

test('estimates the time left only after two articles finished while watching', () => {
  const task = (done) => ({ pages_done: done, pages_total: 6 });
  const seen = {};
  assert.equal(remaining(seen, task(0), 0), null);
  assert.equal(remaining(seen, task(1), 500_000), null);
  assert.equal(remaining(seen, task(2), 620_000), 480_000);
  // Between articles the estimate counts down rather than growing.
  assert.equal(remaining(seen, task(2), 680_000), 420_000);
});

test('does not count an article that was already done when the page opened', () => {
  const seen = {};
  assert.equal(remaining(seen, { pages_done: 3, pages_total: 6 }, 0), null);
  assert.equal(remaining(seen, { pages_done: 4, pages_total: 6 }, 10_000), null);
});

test('says which articles are written, being written or waiting', () => {
  const task = { pages_done: 1, current_page_ids: ['b'] };
  const pages = [{ id: 'a' }, { id: 'b' }, { id: 'c' }];
  assert.deepEqual(pages.map((p, i) => pageState(task, p, i)), ['written', 'writing', 'waiting']);
});
