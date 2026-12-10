/* Notifications: bell with a list of cards + pop-up cards when something new arrives (polls every 20 s). */
(function () {
  "use strict";
  var me = document.currentScript, gid = me && me.getAttribute("data-gid");
  var btn = document.getElementById("notifbtn"), panel = document.getElementById("notifpanel"), badge = document.getElementById("notifn"), box = document.getElementById("toasts");
  if (!gid || !btn || !panel) return;
  var known = null, data = { items: [], total: 0, ui: { title: "Notifications", empty: "" } };

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function card(it, toast) {
    var c = el("div", "nt nt-" + it.kind + (toast ? " toast" : ""));
    var head = el("div", "nt-h"), av;
    if (it.avatar) { av = el("img", "nt-av"); av.src = it.avatar; av.alt = ""; }
    else { av = el("span", "nt-av nt-ini", (it.name || "?").replace(/^#/, "").charAt(0).toUpperCase()); }
    var who = el("div", "nt-w"); who.appendChild(el("b", "", it.name)); who.appendChild(el("small", "", it.title));
    head.appendChild(av); head.appendChild(who);
    if (toast) { var x = el("button", "nt-x", "×"); x.type = "button"; x.setAttribute("aria-label", "Close"); x.addEventListener("click", function () { drop(c); }); head.appendChild(x); }
    c.appendChild(head); c.appendChild(el("p", "nt-t", it.text));
    var a = el("a", "nt-b"); a.href = it.url; a.appendChild(document.createTextNode(it.button + " "));
    a.insertAdjacentHTML("beforeend", '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>');
    c.appendChild(a);
    return c;
  }
  function drop(c) { c.classList.add("out"); setTimeout(function () { if (c.parentNode) c.parentNode.removeChild(c); }, 300); }
  function toast(it) {
    if (!box) return;
    var c = card(it, true); box.appendChild(c);
    while (box.children.length > 3) box.removeChild(box.firstChild);
    setTimeout(function () { if (c.parentNode) drop(c); }, 9000);
  }
  function render() {
    badge.hidden = !data.total; badge.textContent = data.total > 99 ? "99+" : data.total;
    panel.textContent = "";
    var h = el("div", "np-h"); h.appendChild(el("b", "", data.ui.title)); if (data.total) h.appendChild(el("span", "np-c", String(data.total)));
    panel.appendChild(h);
    var list = el("div", "np-l");
    if (!data.items.length) list.appendChild(el("p", "np-e", data.ui.empty));
    data.items.forEach(function (it) { list.appendChild(card(it, false)); });
    panel.appendChild(list);
  }
  function poll() {
    if (document.hidden) return;
    fetch("/guild/" + gid + "/notifs.json", { credentials: "same-origin" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d) return;
      data = d;
      var keys = {}; d.items.forEach(function (i) { keys[i.key] = 1; });
      if (known) d.items.slice().reverse().forEach(function (i) { if (!known[i.key]) toast(i); });
      known = keys; render();
    }).catch(function () {});
  }
  btn.addEventListener("click", function (e) {
    e.stopPropagation(); var open = panel.hidden; panel.hidden = !open; btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.addEventListener("click", function (e) { if (!panel.hidden && !panel.contains(e.target)) { panel.hidden = true; btn.setAttribute("aria-expanded", "false"); } });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") panel.hidden = true; });
  render(); poll(); setInterval(poll, 20000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) poll(); });
})();
