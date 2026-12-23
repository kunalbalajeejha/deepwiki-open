// Reading the codemap stream. Plain script in the browser, require() in tests.
(function (root) {
  // Follow the server's newline-delimited events until the codemap arrives.
  async function follow(chunks, onPhase) {
    let buffer = "", codemap = null, degraded = false;
    const read = (line) => {
      if (!line.trim()) return;
      const event = JSON.parse(line);
      if (event.type === "error") throw new Error(event.message);
      if (event.type === "codemap") codemap = event.data;
      if (event.type !== "phase") return;
      if (event.status === "start") onPhase(event.phase);
      if (event.degraded) degraded = true;
    };
    for await (const chunk of chunks) {
      const lines = (buffer + chunk).split("\n");
      buffer = lines.pop();
      lines.forEach(read);
    }
    read(buffer);
    if (!codemap) throw new Error("The server stopped without a codemap. Check the server log.");
    return { codemap, degraded };
  }

  // Turn step markers such as [1a] into links to that step.
  const linkSteps = (text, ids) =>
    text.replace(/\[(\w+)\](?!\()/g, (marker, id) => (ids.includes(id) ? `[${id}](#step-${id})` : marker));

  const api = { follow, linkSteps };
  if (typeof module !== "undefined") module.exports = api;
  else root.wikiCodemap = api;
})(this);
