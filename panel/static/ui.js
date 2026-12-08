/* OS panel UI: welcome intro, sidebar groups + filter, command palette, count-up, mobile drawer */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var html = document.documentElement;
  var intro = html.classList.contains("intro-on");
  var T = {};
  $$("#i18n [data-k]").forEach(function (e) { T[e.getAttribute("data-k")] = e.textContent; });
  var CHEV = '<svg class="ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';

  /* ---------------------------------------------------------------- welcome intro */
  (function () {
    var el = $("#intro");
    if (!el) return;
    if (!intro) { el.parentNode.removeChild(el); return; }
    try { sessionStorage.setItem("os_intro", "1"); } catch (e) {}
    var title = $("#i-title");
    if (title) {
      var txt = title.textContent; title.textContent = "";
      txt.split("").forEach(function (c, i) {
        var s = document.createElement("span"); s.textContent = c === " " ? " " : c; s.style.setProperty("--k", i); title.appendChild(s);
      });
    }
    var done = false;
    function finish() {
      if (done) return; done = true;
      html.classList.remove("intro-on");
      if (el.parentNode) el.parentNode.removeChild(el);
      countUp(0);
    }
    function skip() { if (done) return; el.classList.add("skip"); setTimeout(finish, 420); }
    $("#i-skip").addEventListener("click", function (e) { e.stopPropagation(); skip(); });
    el.addEventListener("click", skip);
    document.addEventListener("keydown", function (e) { if (!done && (e.key === "Escape" || e.key === "Enter" || e.key === " ")) skip(); });
    setTimeout(finish, 4300);
  })();

  /* ---------------------------------------------------------------- count-up */
  function countUp(delay) {
    $$("[data-count]").forEach(function (el) {
      var n = parseInt(el.getAttribute("data-count"), 10);
      if (isNaN(n) || n < 1 || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      var t0 = null, dur = 900 + Math.min(n, 2000) / 4;
      el.textContent = "0";
      setTimeout(function () {
        requestAnimationFrame(function step(ts) {
          if (t0 === null) t0 = ts;
          var p = Math.min((ts - t0) / dur, 1), e = 1 - Math.pow(1 - p, 3);
          el.textContent = Math.round(n * e).toLocaleString();
          if (p < 1) requestAnimationFrame(step); else el.textContent = String(n);
        });
      }, delay);
    });
  }
  if (!intro) countUp(250);
  else $$("[data-count]").forEach(function (el) { el.textContent = "0"; });      /* animated when the intro ends */

  /* ---------------------------------------------------------------- toasts */
  $$(".flash").forEach(function (f) { f.addEventListener("click", function () { f.style.display = "none"; }); });

  /* ---------------------------------------------------------------- sidebar */
  var side = $("#side");
  if (side) {
    var shut = [];
    try { shut = JSON.parse(localStorage.getItem("side_shut") || "[]"); } catch (e) {}
    var kids = Array.prototype.slice.call(side.children), groups = [], cur = null;
    kids.forEach(function (k) {
      if (k.tagName === "H4") { cur = { h: k, wrap: document.createElement("div"), links: [] }; groups.push(cur); }
      else if (cur) cur.links.push(k);
    });
    groups.forEach(function (g) {
      var grp = document.createElement("div"), inner = document.createElement("div");
      grp.className = "grp"; grp.appendChild(inner);
      g.h.parentNode.insertBefore(grp, g.h.nextSibling);
      g.links.forEach(function (l) { inner.appendChild(l); });
      g.h.insertAdjacentHTML("beforeend", CHEV);
      g.grp = grp; g.key = g.h.textContent.trim();
      var hasActive = !!$("a.on", inner);
      if (shut.indexOf(g.key) > -1 && !hasActive) { grp.classList.add("shut"); g.h.classList.add("shut"); }
      g.h.addEventListener("click", function () {
        var s = grp.classList.toggle("shut"); g.h.classList.toggle("shut", s);
        var i = shut.indexOf(g.key); if (s && i < 0) shut.push(g.key); if (!s && i > -1) shut.splice(i, 1);
        try { localStorage.setItem("side_shut", JSON.stringify(shut)); } catch (e) {}
      });
    });
    try { var v = sessionStorage.getItem("side_scroll"); if (v !== null) side.scrollTop = +v; } catch (e) {}

    var find = $("#sfind");
    if (find) find.addEventListener("input", function () {
      var q = find.value.trim().toLowerCase();
      groups.forEach(function (g) {
        var any = false;
        g.links.forEach(function (l) {
          var ok = !q || l.textContent.toLowerCase().indexOf(q) > -1; l.classList.toggle("hide", !ok); any = any || ok;
        });
        g.h.classList.toggle("hide", !any);
        if (q) { g.grp.classList.remove("shut"); } else if (shut.indexOf(g.key) > -1 && !$("a.on", g.grp)) g.grp.classList.add("shut");
      });
    });

    var burger = $("#burger"), scrim = $("#scrim");
    function nav(open) { document.body.classList.toggle("nav-open", open); }
    if (burger) burger.addEventListener("click", function () { nav(!document.body.classList.contains("nav-open")); });
    if (scrim) scrim.addEventListener("click", function () { nav(false); });
    $$("a", side).forEach(function (a) { a.addEventListener("click", function () { nav(false); }); });
  }

  /* ---------------------------------------------------------------- command palette */
  var items = side ? $$(".side a:not(.guild)").map(function (a) {
    var g = a.closest(".grp"), h = g && g.previousElementSibling;
    return { label: a.textContent.trim().replace(/\s+/g, " "), href: a.getAttribute("href"), group: h && h.tagName === "H4" ? h.textContent.trim() : "", icon: a.innerHTML.split("</svg>")[0] + "</svg>" };
  }) : [];
  if (items.length) {
    var wrap = document.createElement("div"); wrap.className = "pal-wrap";
    wrap.innerHTML = '<div class="pal" role="dialog" aria-modal="true"><div class="pal-in"><svg class="ico" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input type="text" autocomplete="off" spellcheck="false"></div><div class="pal-list"></div><div class="pal-foot"><span><kbd>↵</kbd> ' + (T.go || "") + '</span><span><kbd>Esc</kbd> ' + (T.esc || "") + '</span></div></div>';
    document.body.appendChild(wrap);
    var inp = $("input", wrap), list = $(".pal-list", wrap), sel = 0, shown = [];
    inp.placeholder = T.ph || "Search…";
    var esc = function (s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
    function render() {
      var q = inp.value.trim().toLowerCase();
      shown = items.filter(function (i) { return !q || (i.label + " " + i.group).toLowerCase().indexOf(q) > -1; }).slice(0, 40);
      if (sel >= shown.length) sel = 0;
      list.innerHTML = shown.length ? shown.map(function (i, n) {
        return '<a class="pal-item' + (n === sel ? " sel" : "") + '" href="' + esc(i.href) + '">' + i.icon + "<span>" + esc(i.label) + "</span><small>" + esc(i.group) + "</small></a>";
      }).join("") : '<div class="pal-none">' + (T.none || "") + "</div>";
      var s = $(".sel", list); if (s) s.scrollIntoView({ block: "nearest" });
    }
    function open() { wrap.classList.add("open"); inp.value = ""; sel = 0; render(); setTimeout(function () { inp.focus(); }, 20); }
    function close() { wrap.classList.remove("open"); }
    wrap.addEventListener("mousedown", function (e) { if (e.target === wrap) close(); });
    inp.addEventListener("input", function () { sel = 0; render(); });
    list.addEventListener("mousemove", function (e) { var a = e.target.closest(".pal-item"); if (a) { var n = $$(".pal-item", list).indexOf(a); if (n !== sel) { sel = n; $$(".pal-item", list).forEach(function (x, i) { x.classList.toggle("sel", i === sel); }); } } });
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); wrap.classList.contains("open") ? close() : open(); return; }
      if (!wrap.classList.contains("open")) {
        var t = e.target.tagName; if (e.key === "/" && t !== "INPUT" && t !== "TEXTAREA" && t !== "SELECT") { e.preventDefault(); open(); }
        return;
      }
      if (e.key === "Escape") close();
      else if (e.key === "ArrowDown") { e.preventDefault(); sel = (sel + 1) % Math.max(shown.length, 1); render(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); sel = (sel - 1 + shown.length) % Math.max(shown.length, 1); render(); }
      else if (e.key === "Enter" && shown[sel]) { e.preventDefault(); location.href = shown[sel].href; }
    });
    var kb = $("#kbtn"); if (kb) kb.addEventListener("click", open);
  }
})();
