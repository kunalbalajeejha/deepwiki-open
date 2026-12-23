// The conversation logic of the Ask page. Plain script in the browser, require() in tests.
(function (root) {
  const ROUNDS = 5;

  // Answer the last turn, filling its `stages` as text arrives. A turn is
  // { question, deep, stages }. `send(body, onText)` resolves to the full reply.
  async function answer(turns, send, onUpdate) {
    const turn = turns[turns.length - 1];
    const mode = turn.deep ? "deep_research" : "normal";
    const history = turns.slice(0, -1).flatMap((t) => {
      const reply = t.stages[t.stages.length - 1];
      return reply ? [{ role: "user", content: t.question }, { role: "assistant", content: reply }] : [];
    });
    const messages = [...history, { role: "user", content: turn.question, mode }];

    for (let round = 1; round <= (turn.deep ? ROUNDS : 1); round++) {
      const reply = await send({ messages, research_iteration: round }, (text) => {
        turn.stages[round - 1] = text;
        onUpdate();
      });
      turn.stages[round - 1] = reply;
      if (!reply.trim() || (round > 1 && reply.includes("## Final Conclusion"))) break;
      messages.push({ role: "assistant", content: reply }, { role: "user", content: "Continue the research", mode });
    }
  }

  const api = { answer };
  if (typeof module !== "undefined") module.exports = api;
  else root.wikiChat = api;
})(this);
