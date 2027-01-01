(function () {
  "use strict";

  // Label every table cell with its column header, so CSS can stack rows as cards on phones.
  document.querySelectorAll("main table").forEach(function (table) {
    var headers = [];
    table.querySelectorAll("thead th").forEach(function (th) {
      headers.push(th.textContent.trim());
    });
    table.querySelectorAll("tbody tr").forEach(function (row) {
      Array.prototype.forEach.call(row.children, function (cell, i) {
        if (headers[i]) cell.setAttribute("data-label", headers[i]);
        // Keep all cell content in one grid item, so mobile cards do not split inline text.
        var span = document.createElement("span");
        span.className = "cell";
        while (cell.firstChild) span.appendChild(cell.firstChild);
        cell.appendChild(span);
      });
    });
  });

  // Client-side search over search.json.
  var input = document.getElementById("site-search");
  var box = document.getElementById("search-results");
  if (!input || !box) return;

  var index = null;
  var loading = null;

  function loadIndex() {
    if (index) return Promise.resolve(index);
    if (!loading) {
      loading = fetch(input.getAttribute("data-index"), { cache: "no-cache" })
        .then(function (res) {
          if (!res.ok) throw new Error(res.status);
          return res.json();
        })
        .then(function (data) {
          index = Array.isArray(data) ? data : [];
          return index;
        })
        .catch(function () {
          // Do not cache a failure; let a later search try again.
          loading = null;
          return [];
        });
    }
    return loading;
  }

  function escapeHtml(text) {
    return String(text).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function makeSnippet(text, term) {
    var lower = text.toLowerCase();
    var at = lower.indexOf(term);
    if (at < 0) return text.slice(0, 120) + "…";
    var start = Math.max(0, at - 40);
    var end = Math.min(text.length, at + term.length + 90);
    return (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
  }

  function render() {
    var query = input.value.trim().toLowerCase();
    box.innerHTML = "";
    box.hidden = !query;
    if (!query) return;
    var terms = query.split(/\s+/);
    loadIndex().then(function (pages) {
      if (input.value.trim().toLowerCase() !== query) return; // stale lookup
      var hits = pages.filter(function (page) {
        var haystack = (page.title + " " + page.content).toLowerCase();
        return terms.every(function (term) { return haystack.indexOf(term) >= 0; });
      });
      if (!hits.length) {
        box.innerHTML = '<p class="search-empty">No pages match.</p>';
        return;
      }
      box.innerHTML = hits.slice(0, 8).map(function (page) {
        return '<a class="search-hit" href="' + escapeHtml(page.url) + '">' +
          "<strong>" + escapeHtml(page.title) + "</strong>" +
          "<span>" + escapeHtml(makeSnippet(page.content, query.split(/\s+/)[0])) + "</span>" +
          "</a>";
      }).join("");
    });
  }

  var timer = null;
  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(render, 120);
  });
  input.addEventListener("focus", function () {
    loadIndex();
    if (input.value.trim()) render();
  });
  input.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      input.value = "";
      render();
      input.blur();
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "/") return;
    var el = document.activeElement;
    var tag = el ? el.tagName : "";
    if (tag === "INPUT" || tag === "TEXTAREA" || (el && el.isContentEditable)) return;
    event.preventDefault();
    input.focus();
  });
  document.addEventListener("click", function (event) {
    if (!event.target.closest || !event.target.closest(".site-search")) box.hidden = true;
  });
})();
