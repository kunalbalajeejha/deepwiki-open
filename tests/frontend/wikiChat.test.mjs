import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const { answer } = createRequire(import.meta.url)('../../api/static/chat.js');

// Stands in for the server: records each request and replies from a script.
const server = (...replies) => {
  const requests = [];
  const send = async (body, onText) => {
    requests.push(structuredClone(body));
    const reply = replies[requests.length - 1] ?? 'more';
    onText(reply);
    return reply;
  };
  return { requests, send };
};
const turn = (question, extra) => ({ question, deep: false, stages: [], ...extra });

test('a question is sent with the earlier turns as history', async () => {
  const { requests, send } = server('Second answer');
  const earlier = turn('First?', { stages: ['First answer'] });
  const current = turn('Second?');
  await answer([earlier, current], send, () => {});

  assert.equal(requests.length, 1);
  assert.deepEqual(requests[0].messages, [
    { role: 'user', content: 'First?' },
    { role: 'assistant', content: 'First answer' },
    { role: 'user', content: 'Second?', mode: 'normal' },
  ]);
  assert.deepEqual(current.stages, ['Second answer']);
});

test('deep research continues until the model concludes', async () => {
  const { requests, send } = server('## Research Plan', '## Research Update 2', '## Final Conclusion');
  const current = turn('How?', { deep: true });
  await answer([current], send, () => {});

  assert.deepEqual(requests.map((r) => r.research_iteration), [1, 2, 3]);
  assert.deepEqual(requests[2].messages.map((m) => m.content),
    ['How?', '## Research Plan', 'Continue the research', '## Research Update 2', 'Continue the research']);
  assert.equal(requests[2].messages.at(-1).mode, 'deep_research');
  assert.equal(current.stages.length, 3);
});

test('deep research stops after five rounds', async () => {
  const { requests, send } = server();
  await answer([turn('How?', { deep: true })], send, () => {});
  assert.equal(requests.length, 5);
});

test('an unanswered earlier turn is left out, so history stays in pairs', async () => {
  const { requests, send } = server('ok');
  await answer([turn('Failed?'), turn('Again?')], send, () => {});
  assert.deepEqual(requests[0].messages.map((m) => m.content), ['Again?']);
});

test('text is visible while it is still arriving', async () => {
  const current = turn('Q?');
  const seen = [];
  await answer([current], async (body, onText) => { onText('Hel'); onText('Hello'); return 'Hello'; },
    () => seen.push(current.stages[0]));
  assert.deepEqual(seen, ['Hel', 'Hello']);
});
