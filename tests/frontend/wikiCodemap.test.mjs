import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const { follow, linkSteps } = createRequire(import.meta.url)('../../api/static/codemap.js');

const lines = (...events) => events.map((e) => JSON.stringify(e) + '\n').join('');
async function* pieces(text, size) {
  for (let i = 0; i < text.length; i += size) yield text.slice(i, i + size);
}
const map = { title: 'T', summary: '', sections: [] };

test('reads events split across network chunks and reports each phase', async () => {
  const stream = lines(
    { type: 'phase', phase: 'analyzing', status: 'start' },
    { type: 'phase', phase: 'initial_codemap', status: 'start' },
    { type: 'phase', phase: 'diagrams', status: 'start' },
    { type: 'codemap', data: map },
    { type: 'done' });
  const phases = [];
  const result = await follow(pieces(stream, 7), (phase) => phases.push(phase));

  assert.deepEqual(phases, ['analyzing', 'initial_codemap', 'diagrams']);
  assert.deepEqual(result, { codemap: map, degraded: false });
});

test('reports a result that has no diagrams or guides', async () => {
  const stream = lines({ type: 'phase', phase: 'diagrams', status: 'done', degraded: true }, { type: 'codemap', data: map });
  assert.equal((await follow(pieces(stream, 1000), () => {})).degraded, true);
});

test('throws the server error', async () => {
  const stream = lines({ type: 'error', message: 'Model did not return valid JSON' });
  await assert.rejects(follow(pieces(stream, 1000), () => {}), /valid JSON/);
});

test('throws when the stream ends without a codemap', async () => {
  const stream = lines({ type: 'phase', phase: 'analyzing', status: 'start' });
  await assert.rejects(follow(pieces(stream, 1000), () => {}), /without a codemap/);
});

test('links markers for steps that exist', () => {
  assert.equal(linkSteps('Add [1a], then [2b] and [9z].', ['1a', '2b']),
    'Add [1a](#step-1a), then [2b](#step-2b) and [9z].');
});
