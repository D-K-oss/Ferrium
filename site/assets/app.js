/* Ferrium Blueprint — interazioni del portale statico (nessuna dipendenza esterna oltre a Mermaid locale). */
(function () {
  "use strict";

  var doc = document;
  var body = doc.body;
  var root = body.getAttribute("data-root") || "";
  if (root && root.charAt(root.length - 1) !== "/") root += "/";

  function $(selector, ctx) {
    return (ctx || doc).querySelector(selector);
  }

  function $all(selector, ctx) {
    return Array.prototype.slice.call((ctx || doc).querySelectorAll(selector));
  }

  /* ------------------------------------------------------------ Sidebar mobile */
  var menuBtn = $(".menu-btn");
  var sidebarOverlay = $(".sidebar-overlay");

  function setSidebar(open) {
    body.classList.toggle("sidebar-open", open);
    if (menuBtn) menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
  }

  if (menuBtn) {
    menuBtn.addEventListener("click", function () {
      setSidebar(!body.classList.contains("sidebar-open"));
    });
  }
  if (sidebarOverlay) {
    sidebarOverlay.addEventListener("click", function () {
      setSidebar(false);
    });
  }
  doc.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && body.classList.contains("sidebar-open")) {
      setSidebar(false);
    }
  });

  /* ------------------------------------------------------------ Mermaid render */
  function renderMermaid() {
    var nodes = $all("pre.mermaid");
    if (!nodes.length) return;

    if (typeof window.mermaid === "undefined") {
      nodes.forEach(function (node) {
        node.classList.add("mermaid-error");
        var note = doc.createElement("p");
        note.className = "diagram-error";
        note.textContent = "Libreria Mermaid non disponibile: il sorgente del diagramma è mostrato sotto.";
        if (node.parentNode) node.parentNode.insertBefore(note, node);
      });
      return;
    }

    var styles = window.getComputedStyle(body);
    try {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "base",
        fontFamily: styles.fontFamily || "sans-serif",
        themeVariables: {
          fontFamily: styles.fontFamily || "sans-serif",
          fontSize: "15px",
          primaryColor: "#eff6ff",
          primaryBorderColor: "#60a5fa",
          primaryTextColor: "#0f172a",
          lineColor: "#64748b",
          secondaryColor: "#ecfeff",
          tertiaryColor: "#f8fafc",
          clusterBkg: "#f8fafc",
          clusterBorder: "#cbd5e1",
          edgeLabelBackground: "#ffffff",
          actorBkg: "#eff6ff",
          actorBorder: "#60a5fa",
          signalColor: "#334155",
          labelBoxBkgColor: "#eff6ff",
          labelBoxBorderColor: "#60a5fa",
          noteBkgColor: "#fef9c3",
          noteBorderColor: "#facc15",
          activationBkgColor: "#dbeafe"
        },
        flowchart: { useMaxWidth: true, htmlLabels: true, curve: "basis", padding: 12 },
        sequence: { useMaxWidth: true, wrap: true, actorMargin: 44, messageMargin: 36, noteMargin: 10, mirrorActors: false },
        gantt: { useMaxWidth: true, leftPadding: 180 },
        c4: { useMaxWidth: true }
      });
    } catch (err) {
      // If initialize fails, fall through to per-node run (which reports errors).
      console.warn("Mermaid initialize warning", err);
    }

    nodes.reduce(function (chain, node) {
      return chain.then(function () {
        return window.mermaid
          .run({ nodes: [node], suppressErrors: true })
          .then(function () {
            if (!node.querySelector("svg")) throw new Error("SVG non generato");
          })
          .catch(function (err) {
            console.warn("Mermaid render error", err);
            node.classList.add("mermaid-error");
            var note = doc.createElement("p");
            note.className = "diagram-error";
            note.textContent = "Rendering non riuscito: il sorgente Mermaid è mostrato qui sotto.";
            if (node.parentNode) node.parentNode.insertBefore(note, node);
          });
      });
    }, Promise.resolve());
  }

  /* ------------------------------------------------------------------ Lightbox */
  var lightbox = $("#lightbox");
  var lightboxBody = lightbox ? $(".lightbox-body", lightbox) : null;
  var lightboxTitle = lightbox ? $(".lightbox-title", lightbox) : null;
  var lightboxClose = lightbox ? $(".lightbox-close", lightbox) : null;
  var lightboxRestore = null;

  function clearLightbox() {
    if (lightboxRestore) {
      var restore = lightboxRestore;
      lightboxRestore = null;
      restore();
    }
  }

  function openLightbox(title, prepare) {
    if (!lightbox || !lightboxBody) return;
    if (lightbox.open) {
      clearLightbox();
    }
    lightboxBody.replaceChildren();
    if (lightboxTitle) lightboxTitle.textContent = title || "Diagramma";
    lightboxRestore = prepare(lightboxBody) || null;
    if (typeof lightbox.showModal === "function") {
      lightbox.showModal();
    } else {
      lightbox.setAttribute("open", "open");
    }
    lightboxBody.scrollTop = 0;
    lightboxBody.scrollLeft = 0;
  }

  if (lightbox) {
    lightbox.addEventListener("close", clearLightbox);
    if (lightboxClose) {
      lightboxClose.addEventListener("click", function () {
        lightbox.close();
      });
    }
    lightbox.addEventListener("click", function (event) {
      if (event.target === lightbox) lightbox.close();
    });
  }

  function zoomDiagram(svg, title) {
    if (!svg) return;
    openLightbox(title, function (holder) {
      var parent = svg.parentNode;
      var placeholder = doc.createComment("diagram-placeholder");
      parent.insertBefore(placeholder, svg);
      holder.appendChild(svg);
      return function () {
        if (placeholder.parentNode) placeholder.parentNode.replaceChild(svg, placeholder);
      };
    });
  }

  function zoomImage(img) {
    var clone = img.cloneNode(false);
    clone.classList.remove("zoomable");
    clone.removeAttribute("tabindex");
    clone.removeAttribute("role");
    clone.removeAttribute("style");
    openLightbox(img.getAttribute("alt") || "Figura", function (holder) {
      holder.appendChild(clone);
      return function () {
        holder.replaceChildren();
      };
    });
  }

  doc.addEventListener("click", function (event) {
    var zoomBtn = event.target.closest ? event.target.closest("[data-zoom]") : null;
    if (zoomBtn) {
      var card = zoomBtn.closest(".diagram-card");
      if (!card) return;
      var svg = card.querySelector("pre.mermaid svg") || card.querySelector("svg");
      if (!svg) return;
      var heading = card.getAttribute("data-title") || (card.querySelector("h3, figcaption") ? card.querySelector("h3, figcaption").textContent : "") || "Diagramma";
      zoomDiagram(svg, heading.trim());
      return;
    }
    var zoomImg = event.target.closest ? event.target.closest("img.zoomable") : null;
    if (zoomImg) zoomImage(zoomImg);
  });

  doc.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" && event.key !== " ") return;
    var target = event.target;
    if (target && target.matches && target.matches("img.zoomable")) {
      event.preventDefault();
      zoomImage(target);
    }
  });

  $all("img.zoomable").forEach(function (img) {
    if (!img.hasAttribute("tabindex")) img.setAttribute("tabindex", "0");
    img.setAttribute("role", "button");
  });

  /* -------------------------------------------------------------------- Search */
  var searchDialog = $("#search-dialog");
  var searchInput = searchDialog ? $("#search-input", searchDialog) : null;
  var searchResults = searchDialog ? $(".search-results", searchDialog) : null;
  var searchHint = searchDialog ? $(".search-hint", searchDialog) : null;
  var searchClose = searchDialog ? $(".search-close", searchDialog) : null;
  var searchData = null;
  var searchDataPromise = null;
  var searchTimer = null;
  var activeIndex = -1;
  var currentLinks = [];

  var ACCENTS = {
    "à": "a", "á": "a", "â": "a", "ä": "a", "è": "e", "é": "e", "ê": "e", "ë": "e",
    "ì": "i", "í": "i", "î": "i", "ï": "i", "ò": "o", "ó": "o", "ô": "o", "ö": "o",
    "ù": "u", "ú": "u", "û": "u", "ü": "u", "ç": "c", "ñ": "n"
  };

  function fold(value) {
    var lower = String(value || "").toLowerCase();
    var out = "";
    for (var i = 0; i < lower.length; i++) {
      var ch = lower.charAt(i);
      out += Object.prototype.hasOwnProperty.call(ACCENTS, ch) ? ACCENTS[ch] : ch;
    }
    return out;
  }

  function loadSearchIndex() {
    if (searchData) return Promise.resolve(searchData);
    if (searchDataPromise) return searchDataPromise;
    searchDataPromise = fetch(root + "search-index.json")
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (data) {
        searchData = Array.isArray(data.pages) ? data.pages : [];
        return searchData;
      })
      .catch(function (err) {
        console.warn("Impossibile caricare l'indice di ricerca", err);
        searchData = [];
        return searchData;
      });
    return searchDataPromise;
  }

  function appendHighlighted(el, text, tokens) {
    var folded = fold(text);
    var ranges = [];
    tokens.forEach(function (token) {
      var from = 0;
      while (from <= folded.length) {
        var idx = folded.indexOf(token, from);
        if (idx === -1) break;
        ranges.push([idx, idx + token.length]);
        from = idx + Math.max(1, token.length);
      }
    });
    ranges.sort(function (a, b) { return a[0] - b[0]; });
    var merged = [];
    ranges.forEach(function (range) {
      var last = merged[merged.length - 1];
      if (last && range[0] <= last[1]) {
        last[1] = Math.max(last[1], range[1]);
      } else {
        merged.push([range[0], range[1]]);
      }
    });
    var cursor = 0;
    merged.forEach(function (range) {
      if (range[0] > cursor) el.appendChild(doc.createTextNode(text.slice(cursor, range[0])));
      var mark = doc.createElement("mark");
      mark.textContent = text.slice(range[0], range[1]);
      el.appendChild(mark);
      cursor = range[1];
    });
    if (cursor < text.length) el.appendChild(doc.createTextNode(text.slice(cursor)));
  }

  function setActiveResult(index) {
    if (!currentLinks.length) return;
    activeIndex = (index + currentLinks.length) % currentLinks.length;
    currentLinks.forEach(function (link, i) {
      link.classList.toggle("is-active", i === activeIndex);
    });
    var active = currentLinks[activeIndex];
    if (active && active.scrollIntoView) active.scrollIntoView({ block: "nearest" });
  }

  function showSearchMessage(message) {
    if (!searchResults) return;
    searchResults.replaceChildren();
    var li = doc.createElement("li");
    li.className = "search-empty";
    li.textContent = message;
    searchResults.appendChild(li);
    currentLinks = [];
    activeIndex = -1;
  }

  function renderSearchResults(results, tokens, query) {
    if (!searchResults) return;
    searchResults.replaceChildren();
    currentLinks = [];
    activeIndex = -1;

    if (!query.trim()) {
      showSearchMessage("Cerca in documenti, ADR, diagrammi e template. Prova: «FinOps», «Strangler», «guardrail», «token».");
      return;
    }
    if (!results.length) {
      showSearchMessage("Nessun risultato per «" + query.trim() + "». Prova con un termine più breve.");
      return;
    }

    results.forEach(function (result) {
      var page = result.page;
      var li = doc.createElement("li");
      var link = doc.createElement("a");
      link.className = "search-result";
      link.href = root + page.url;

      var top = doc.createElement("span");
      top.className = "result-top";
      var title = doc.createElement("span");
      title.className = "result-title";
      title.textContent = page.title;
      var group = doc.createElement("span");
      group.className = "result-group";
      group.textContent = page.group || "";
      top.appendChild(title);
      top.appendChild(group);

      var snippet = doc.createElement("p");
      snippet.className = "result-snippet";
      var text = page.text || "";
      var pos = result.pos;
      var start = Math.max(0, pos - 80);
      var end = Math.min(text.length, pos + 190);
      var excerpt = (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
      appendHighlighted(snippet, excerpt, tokens);

      link.appendChild(top);
      link.appendChild(snippet);
      li.appendChild(link);
      searchResults.appendChild(li);
      currentLinks.push(link);
    });
  }

  function runSearch(query) {
    var tokens = fold(query).split(/\s+/).filter(Boolean).slice(0, 6);
    if (!tokens.length) {
      renderSearchResults([], [], query);
      return;
    }
    if (!searchData) {
      showSearchMessage("Caricamento indice…");
      return;
    }
    var scored = [];
    searchData.forEach(function (page) {
      var title = fold(page.title);
      var text = fold(page.text);
      var headings = fold((page.headings || []).join(" \n "));
      var score = 0;
      var firstPos = -1;
      var matchedAll = true;
      for (var i = 0; i < tokens.length; i++) {
        var token = tokens[i];
        var inTitle = title.indexOf(token) !== -1;
        var inHeadings = headings.indexOf(token) !== -1;
        var pos = text.indexOf(token);
        if (!inTitle && !inHeadings && pos === -1) {
          matchedAll = false;
          break;
        }
        if (inTitle) score += 40;
        if (inHeadings) score += 12;
        if (pos !== -1) {
          score += 4;
          var count = 0;
          var from = 0;
          while (count < 6) {
            var found = text.indexOf(token, from);
            if (found === -1) break;
            count += 1;
            from = found + token.length;
          }
          score += count;
          if (firstPos === -1 || pos < firstPos) firstPos = pos;
        }
      }
      if (matchedAll) scored.push({ page: page, score: score, pos: firstPos < 0 ? 0 : firstPos });
    });
    scored.sort(function (a, b) {
      return b.score - a.score || String(a.page.title).localeCompare(String(b.page.title));
    });
    renderSearchResults(scored.slice(0, 12), tokens, query);
  }

  function openSearch() {
    if (!searchDialog) return;
    if (!searchDialog.open) {
      if (typeof searchDialog.showModal === "function") searchDialog.showModal();
      else searchDialog.setAttribute("open", "open");
    }
    if (searchInput) {
      searchInput.focus();
      searchInput.select();
    }
    loadSearchIndex().then(function () {
      if (searchInput) runSearch(searchInput.value);
    });
    if (!searchInput || !searchInput.value.trim()) {
      showSearchMessage("Caricamento indice…");
    }
  }

  if (searchDialog) {
    $all("[data-search-open]").forEach(function (btn) {
      btn.addEventListener("click", openSearch);
    });
    if (searchClose) {
      searchClose.addEventListener("click", function () {
        searchDialog.close();
      });
    }
    searchDialog.addEventListener("click", function (event) {
      if (event.target === searchDialog) searchDialog.close();
    });
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        clearTimeout(searchTimer);
        var value = searchInput.value;
        searchTimer = setTimeout(function () {
          if (!searchData) {
            loadSearchIndex().then(function () { runSearch(value); });
          } else {
            runSearch(value);
          }
        }, 90);
      });
      searchInput.addEventListener("keydown", function (event) {
        if (event.key === "ArrowDown") {
          event.preventDefault();
          setActiveResult(activeIndex + 1);
        } else if (event.key === "ArrowUp") {
          event.preventDefault();
          setActiveResult(activeIndex - 1);
        } else if (event.key === "Enter") {
          if (currentLinks.length) {
            event.preventDefault();
            var target = currentLinks[activeIndex >= 0 ? activeIndex : 0];
            if (target) window.location.href = target.href;
          }
        }
      });
    }
    if (searchHint) {
      searchHint.textContent = "↑ ↓ per navigare · Invio per aprire · Esc per chiudere";
    }
  }

  doc.addEventListener("keydown", function (event) {
    var target = event.target;
    var typing = target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable);
    if ((event.key === "k" || event.key === "K") && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      openSearch();
    } else if (event.key === "/" && !typing && !(searchDialog && searchDialog.open)) {
      event.preventDefault();
      openSearch();
    }
  });

  /* -------------------------------------------------------- TOC scrollspy */
  function initScrollSpy() {
    var links = $all(".toc a[href^='#']");
    if (!links.length || !("IntersectionObserver" in window)) return;
    var byId = {};
    links.forEach(function (link) {
      var id = "";
      try {
        id = decodeURIComponent(link.hash.slice(1));
      } catch (err) {
        id = link.hash.slice(1);
      }
      if (id) byId[id] = link;
    });
    var headings = Object.keys(byId)
      .map(function (id) { return doc.getElementById(id); })
      .filter(Boolean);
    if (!headings.length) return;

    var visible = {};
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          visible[entry.target.id] = entry.isIntersecting;
        });
        for (var i = 0; i < headings.length; i++) {
          var heading = headings[i];
          if (visible[heading.id]) {
            links.forEach(function (link) { link.classList.remove("is-active"); });
            byId[heading.id].classList.add("is-active");
            break;
          }
        }
      },
      { rootMargin: "-84px 0px -68% 0px", threshold: 0 }
    );
    headings.forEach(function (heading) { observer.observe(heading); });
  }

  /* --------------------------------------------------------------------- Init */
  function init() {
    renderMermaid();
    initScrollSpy();
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
