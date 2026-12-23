// Link handling for the wiki page. Plain script in the browser, require() in tests.
(function (root) {
  const slug = (text) => text.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s+/g, "-");

  // Turn the model's citations of source files into links to the source viewer.
  function linkCitations(markdown, files, { repo, lang }) {
    const known = new Map();
    const names = new Map();
    for (const file of files) {
      const path = file.replace(/^[\\/]+/, "");
      known.set(path, path);
      const name = path.split(/[\\/]/).pop();
      names.set(name, names.has(name) && names.get(name) !== path ? null : path);
    }
    const citation = /\[\/?([^\][\n]+?)(?::(\d+)(?:-(\d+))?)?\](?:\([^)\n]*\))?/g;
    // Odd parts are code (fenced or inline), which stays exactly as written.
    return markdown.split(/(```[\s\S]*?```|`[^`\n]*`)/).map((part, i) => i % 2 ? part :
      part.replace(citation, (match, cited, start, end) => {
        const path = known.get(cited) || names.get(cited);
        if (!path) return match;
        const lines = start ? (end ? `${start}-${end}` : start) : "";
        const query = new URLSearchParams({ repo, lang, file: path, ...(lines && { lines }) });
        return `[${path}${lines && ":" + lines}](#${query})`;
      })).join("");
  }

  const api = { slug, linkCitations };
  if (typeof module !== "undefined") module.exports = api;
  else root.wikiLinks = api;
})(this);
