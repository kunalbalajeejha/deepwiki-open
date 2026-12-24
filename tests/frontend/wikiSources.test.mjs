import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const { foldSources } = createRequire(import.meta.url)('../../api/static/sources.js');
const block = (n, items, indent = '') => [
  `${indent}<details class="sources"><summary>Sources (${n})</summary>`, '',
  ...items.map((item) => `${indent}- ${item}`), '', `${indent}</details>`].join('\n');

test('moves the sources at the end of a paragraph into a closed list', () => {
  assert.equal(foldSources('The app has layers. Sources: [a.swift:1-2](#a), [b.swift](#b)'),
    `The app has layers.\n\n${block(2, ['[a.swift:1-2](#a)', '[b.swift](#b)'])}\n`);
});

test('handles a line that is only sources, in bold, with a full stop', () => {
  assert.equal(foldSources('**Sources:** [a.py:1-2].'), `${block(1, ['[a.py:1-2]'])}\n`);
});

test('removes the brackets around parenthesised sources', () => {
  assert.equal(foldSources('It retries (Sources: [a.py:3](u)). Then stops.'),
    `It retries. Then stops.\n\n${block(1, ['[a.py:3](u)'])}\n`);
});

test('keeps the list inside its bullet point', () => {
  assert.equal(foldSources('- Saves the file. Sources: [a.py](u)'),
    `- Saves the file.\n\n${block(1, ['[a.py](u)'], '  ')}\n`);
});

test('leaves code blocks, tables and ordinary prose alone', () => {
  for (const text of ['```\nSources: [a](u)\n```', '| x | Sources: [a](u) |', 'Sources: the README.']) {
    assert.equal(foldSources(text), text);
  }
});
