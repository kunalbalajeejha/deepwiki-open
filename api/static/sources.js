// Folding "Sources: [..], [..]" lines into a closed list. Plain script in the browser, require() in tests.
(function (root) {
  const ITEM = String.raw`\[[^\[\]]+\](?:\([^()\s]*(?:\([^()\s]*\)[^()\s]*)*\))?`;
  const LIST = String.raw`(?:\*\*)?Sources?:(?:\*\*)?\s*(${ITEM}(?:\s*[,;]\s*${ITEM})*)`;
  // Bare, or wrapped in brackets; a full stop right after belongs to the sources.
  const SOURCES = new RegExp(String.raw`[ \t]*(?:\(${LIST}\)|${LIST}(?:\.(?=\s*$))?)`, "g");

  function foldLine(line) {
    const found = [];
    const text = line.replace(SOURCES, (all, wrapped, bare) => {
      found.push(...(wrapped || bare).match(new RegExp(ITEM, "g")));
      return "";
    });
    if (!found.length) return line;

    // Inside a bullet or numbered point, the list is indented to stay in it.
    const indent = " ".repeat((line.match(/^\s*(?:[-*+]|\d+\.)\s+|^\s+/)?.[0] || "").length);
    const block = [`<details class="sources"><summary>Sources (${found.length})</summary>`, "",
      ...found.map((item) => `- ${item}`), "", "</details>"]
      .map((row) => (row ? indent + row : row)).join("\n");
    const rest = text.trim() && !/^\s*(?:[-*+]|\d+\.)\s*$/.test(text) ? `${text.trimEnd()}\n\n` : "";
    return `${rest}${block}\n`;
  }

  function foldSources(markdown) {
    let fence = null;
    return markdown.split("\n").map((line) => {
      const mark = line.match(/^\s*(```+|~~~+)/)?.[1];
      if (mark && !fence) fence = mark;
      else if (mark && mark.startsWith(fence)) fence = null;
      else if (!fence && !line.trimStart().startsWith("|")) return foldLine(line);
      return line;
    }).join("\n");
  }

  const api = { foldSources };
  if (typeof module !== "undefined") module.exports = api;
  else root.wikiSources = api;
})(this);
