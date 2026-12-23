// Describing a running wiki job. Plain script in the browser, require() in tests.
(function (root) {
  function duration(ms) {
    const s = Math.max(0, Math.round(ms / 1000));
    if (s < 60) return `${s} s`;
    if (s < 3600) return `${Math.floor(s / 60)} min ${s % 60} s`;
    return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min`;
  }

  // Time left, or null until two articles have finished while watching: the gap
  // between two finishes is the first full article time we can measure.
  // `seen` is an object the caller keeps for one job.
  function remaining(seen, task, now) {
    if (seen.done === undefined) seen.done = task.pages_done;
    if (task.pages_done > seen.done) {
      if (!seen.first) seen.first = { done: task.pages_done, at: now };
      seen.last = { done: task.pages_done, at: now };
      seen.done = task.pages_done;
    }
    const { first, last } = seen;
    if (!first || last.done === first.done) return null;
    const each = (last.at - first.at) / (last.done - first.done);
    return Math.max(0, each * (task.pages_total - last.done) - (now - last.at));
  }

  // The server lists pages being written; the rest are done in order.
  function pageState(task, page, index) {
    const current = task.current_page_ids || [];
    if (current.includes(page.id)) return "writing";
    return index < task.pages_done + current.length ? "written" : "waiting";
  }

  const api = { duration, remaining, pageState };
  if (typeof module !== "undefined") module.exports = api;
  else root.wikiProgress = api;
})(this);
