/* Music page: shows the player, queue, likes and playlists, and sends the actions to the bot.
   Everything shown comes from the server; text is always inserted with textContent. */
(function () {
  var L_ASKED = "asked by ", L_IN = "In ";
  var root = document.getElementById("mu");
  if (!root) return;
  var GID = root.dataset.gid, CSRF = root.dataset.csrf;
  var S = null;                 // last state from the server
  var LIB = { likes: [], playlists: [] };
  var base = { pos: 0, at: 0, paused: true, dur: 0 };
  var busy = false;

  function $(s) { return document.querySelector(s); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function icon(path, size) {
    var ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", size || 18); s.setAttribute("height", size || 18);
    s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor"); s.setAttribute("stroke-width", "2");
    s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round"); s.setAttribute("aria-hidden", "true");
    path.split("|").forEach(function (d) { var p = document.createElementNS(ns, "path"); p.setAttribute("d", d); s.appendChild(p); });
    return s;
  }
  var ICON = {
    play: "M7 4v16l13-8z", pause: "M8 4v16|M16 4v16", skip: "M5 4v16l11-8z|M19 5v14", stop: "M6 6h12v12H6z",
    loop: "M17 2l4 4-4 4|M3 11V9a3 3 0 0 1 3-3h15|M7 22l-4-4 4-4|M21 13v2a3 3 0 0 1-3 3H3",
    shuffle: "M16 3h5v5|M4 20 21 3|M21 16v5h-5|M15 15l6 6|M4 4l5 5",
    heart: "M12 21s-7-4.5-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.5-9.5 9-9.5 9z",
    plus: "M12 5v14|M5 12h14", x: "M6 6l12 12|M18 6 6 18", list: "M8 6h13|M8 12h13|M8 18h13|M3 6h.01|M3 12h.01|M3 18h.01",
    vol: "M11 5 6 9H3v6h3l5 4z|M15.5 8.5a5 5 0 0 1 0 7"
  };

  function fmt(sec) {
    sec = Math.max(0, Math.floor(sec || 0));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? h + ":" + (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s : m + ":" + (s < 10 ? "0" : "") + s;
  }
  function dur(t) { return t ? fmt(t) : "live"; }

  var toastT = null;
  function toast(msg, ok) {
    var t = $("#mu-toast"); t.textContent = msg; t.className = "mu-toast " + (ok === false ? "bad" : "good"); t.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { t.hidden = true; }, 3800);
  }

  function post(action, data) {
    var body = JSON.stringify(Object.assign({ action: action }, data || {}));
    return fetch("/guild/" + GID + "/music/act", { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF": CSRF }, body: body, credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .catch(function () { return { ok: false, msg: "The panel could not reach the bot. Try again." }; });
  }
  function run(action, data, quiet) {
    return post(action, data).then(function (r) {
      if (r.msg && !(quiet && r.ok)) toast(r.msg, r.ok);
      refresh(); if (/like|pl_|unlike/.test(action)) loadLib();
      return r;
    });
  }
  function ctl(op, arg) { return run("ctl", { op: op, arg: arg }, true); }

  /* ------------------------------------------------------------------ player */
  function track(t) { return { url: t.url, title: t.title, duration: t.duration, thumb: t.thumb }; }

  function thumb(url, cls) {
    var box = el("div", cls || "mu-th");
    if (url) { var i = document.createElement("img"); i.src = url; i.alt = ""; i.loading = "lazy"; i.referrerPolicy = "no-referrer"; box.appendChild(i); }
    else box.appendChild(icon("M9 18V5l11-2v13|M6 18h.01|M17 16h.01", 22));
    return box;
  }
  function btn(label, ic, cls, fn, title) {
    var b = el("button", "mu-btn " + (cls || "")); b.type = "button";
    if (ic) b.appendChild(icon(ICON[ic] || ic, 16));
    if (label) b.appendChild(el("span", null, label));
    if (title) { b.title = title; b.setAttribute("aria-label", title); }
    b.addEventListener("click", fn); return b;
  }
  function round(ic, title, fn, cls) {
    var b = el("button", "mu-round " + (cls || "")); b.type = "button"; b.title = title; b.setAttribute("aria-label", title);
    b.appendChild(icon(ICON[ic], 20)); b.addEventListener("click", fn); return b;
  }

  function renderPlayer() {
    var box = $("#mu-pbody"), bg = $("#mu-bg"); box.textContent = "";
    var s = S, me = s.me || {};
    bg.style.backgroundImage = s.now && s.now.thumb ? "url('" + s.now.thumb.replace(/'/g, "%27") + "')" : "none";
    if (!s.enabled) { box.appendChild(info("Music is turned off", "An admin can turn it back on in the panel settings.")); return; }
    if (!s.ready) {
      var m = info("Music is not ready yet", "The host is missing: " + s.missing + ". The owner can fix it by adding these packages.");
      box.appendChild(m); return;
    }
    if (!s.connected) {
      var w = info("The bot is resting", me.in_voice ? "You are in " + me.channel + ". Add a song, or call the bot to your channel." : "Join a voice channel on Discord first, then add a song: the bot comes to you.");
      if (me.in_voice) w.appendChild(btn("Call the bot to my channel", "vol", "pri", function () { run("join"); }));
      box.appendChild(w); return;
    }
    if (!s.visible) {
      var v = info("The bot is in " + s.channel.name, s.channel.listeners + " listening. Join this voice channel on Discord to see and control the music.");
      if (!me.in_voice) v.appendChild(el("p", "mu-help", "You are not in a voice channel."));
      else if (!me.same) { v.appendChild(el("p", "mu-help", "You are in " + me.channel + ".")); v.appendChild(btn("Call the bot to my channel", "vol", "pri", function () { run("join"); })); }
      box.appendChild(v); return;
    }
    var n = s.now;
    if (!n) {
      var e = info("Nothing is playing", "The bot is in " + s.channel.name + ". Add a song on the right.");
      box.appendChild(e); box.appendChild(controlsRow(false)); return;
    }
    var top = el("div", "mu-now");
    top.appendChild(thumb(n.thumb, "mu-cover"));
    var meta = el("div", "mu-meta");
    meta.appendChild(el("span", "mu-kicker", s.paused ? "Paused" : "Now playing"));
    var a = el("a", "mu-title", n.title); a.href = n.url; a.target = "_blank"; a.rel = "noopener noreferrer"; meta.appendChild(a);
    meta.appendChild(el("span", "mu-sub", (n.uploader ? n.uploader + " · " : "") + (n.by ? L_ASKED + n.by : "")));
    meta.appendChild(el("span", "mu-sub", L_IN + s.channel.name + " · " + s.channel.listeners + " listening"));
    top.appendChild(meta); box.appendChild(top);
    var bar = el("div", "mu-bar"), fill = el("i"); fill.id = "mu-fill"; bar.appendChild(fill); box.appendChild(bar);
    var times = el("div", "mu-times"); var t1 = el("span", null, "0:00"), t2 = el("span", null, dur(n.duration)); t1.id = "mu-t1"; times.appendChild(t1); times.appendChild(t2); box.appendChild(times);
    box.appendChild(controlsRow(true));
  }
  function info(title, text) {
    var d = el("div", "mu-info"); d.appendChild(el("b", null, title)); d.appendChild(el("p", null, text)); return d;
  }
  function controlsRow(hasTrack) {
    var s = S, can = s.me.can_control, row = el("div", "mu-ctl");
    var mk = function (ic, title, fn, cls) { var b = round(ic, title, fn, cls); if (!can) { b.disabled = true; b.title = "Join the voice channel to control the music"; } return b; };
    if (hasTrack) {
      row.appendChild(mk(s.paused ? "play" : "pause", s.paused ? "Resume" : "Pause", function () { ctl(s.paused ? "resume" : "pause"); }, "big"));
      row.appendChild(mk("skip", "Skip", function () { ctl("skip"); }));
    }
    row.appendChild(mk("stop", "Stop and empty the queue", function () { ctl("stop"); }));
    var lp = mk("loop", "Loop: " + ({ off: "off", track: "this track", queue: "the queue" }[s.loop]), function () { ctl("loop", { off: "track", track: "queue", queue: "off" }[s.loop]); }, s.loop !== "off" ? "on" : "");
    if (s.loop === "track") lp.appendChild(el("sup", null, "1"));
    row.appendChild(lp);
    row.appendChild(mk("shuffle", "Shuffle the queue", function () { ctl("shuffle"); }));
    if (hasTrack) {
      var lk = round("heart", "Like this song", function () { run("like"); }); row.appendChild(lk);
      var pb = round("list", "Save in a playlist", function (ev) { pickPlaylist(function (id) { run("pl_add", { id: id, track: "now" }); }, ev.currentTarget); }); row.appendChild(pb);
    }
    var vol = el("label", "mu-vol"); vol.appendChild(icon(ICON.vol, 16));
    var r = document.createElement("input"); r.type = "range"; r.min = 0; r.max = s.max_volume; r.value = s.volume; r.disabled = !can; r.setAttribute("aria-label", "Volume");
    var tv; var out = el("span", null, s.volume + "%");
    r.addEventListener("input", function () { out.textContent = r.value + "%"; clearTimeout(tv); tv = setTimeout(function () { ctl("volume", +r.value); }, 250); });
    vol.appendChild(r); vol.appendChild(out); row.appendChild(vol);
    var lv = btn("Make the bot leave", null, "ghost sm", function () { run("leave"); }); lv.disabled = !can; row.appendChild(lv);
    return row;
  }

  /* ------------------------------------------------------------------ queue */
  function trackRow(t, opts) {
    var r = el("div", "mu-item");
    if (opts.n) r.appendChild(el("span", "mu-n", opts.n));
    r.appendChild(thumb(t.thumb));
    var m = el("div", "mu-im"); var a = el("a", "mu-it", t.title); a.href = t.url; a.target = "_blank"; a.rel = "noopener noreferrer"; m.appendChild(a);
    m.appendChild(el("span", "mu-is", dur(t.duration) + (t.by ? " · " + t.by : "") + (t.uploader && !t.by ? " · " + t.uploader : ""))); r.appendChild(m);
    var act = el("div", "mu-ia");
    (opts.actions || []).forEach(function (x) { act.appendChild(x); });
    r.appendChild(act); return r;
  }
  function mini(ic, title, fn, dis) {
    var b = el("button", "mu-mini"); b.type = "button"; b.title = title; b.setAttribute("aria-label", title); b.appendChild(icon(ICON[ic], 16));
    b.addEventListener("click", fn); if (dis) b.disabled = true; return b;
  }
  function renderQueue() {
    var s = S, box = $("#mu-queue"); box.textContent = "";
    $("#mu-qcount").textContent = s.visible ? s.queue_total + " · " + fmt(s.queue_seconds) : "—";
    $("#mu-qtools").hidden = !(s.visible && s.me.can_control);
    if (!s.visible) { box.appendChild(el("p", "mu-empty", s.connected ? "The queue is shown to people in the bot's voice channel." : "The bot is not in a voice channel.")); return; }
    if (!s.queue.length) { box.appendChild(el("p", "mu-empty", "The queue is empty. Add something!")); return; }
    var can = s.me.can_control;
    s.queue.forEach(function (t, i) {
      box.appendChild(trackRow(t, { n: i + 1, actions: [
        mini("play", "Play it now", function () { ctl("jump", i + 1); }, !can),
        mini("heart", "Like", function () { run("like_add", { track: track(t) }); }),
        mini("list", "Save in a playlist", function (ev) { pickPlaylist(function (id) { run("pl_add", { id: id, track: track(t) }); }, ev.currentTarget); }),
        mini("x", "Remove from the queue", function () { ctl("remove", i + 1); }, !can)] }));
    });
    if (s.queue_total > s.queue.length) box.appendChild(el("p", "mu-empty", "…and " + (s.queue_total - s.queue.length) + " more"));
  }

  /* ------------------------------------------------------------------ owner */
  function renderOwner() {
    var s = S, box = $("#mu-owner"); box.hidden = !s.me.manager; if (!s.me.manager) return;
    var sel = $("#mu-chan");
    if (sel.dataset.n !== String(s.voice_channels.length)) {
      sel.textContent = ""; s.voice_channels.forEach(function (c) { var o = document.createElement("option"); o.value = c.id; o.textContent = "🔊 " + c.name; sel.appendChild(o); });
      sel.dataset.n = s.voice_channels.length;
    }
    var d = $("#mu-diag"); d.textContent = "";
    if (s.diag) [["yt-dlp", s.diag.ytdlp], ["ffmpeg", s.diag.ffmpeg], ["PyNaCl", s.diag.nacl], ["davey", s.diag.davey], ["Cookies file", s.diag.cookies]].forEach(function (x) {
      var ok = !!x[1], c = el("span", "mu-chip " + (ok ? "ok" : (x[0] === "Cookies file" ? "off" : "bad")), x[0] + (typeof x[1] === "string" ? " " + x[1] : ok ? "" : x[0] === "Cookies file" ? " (optional)" : " missing"));
      d.appendChild(c);
    });
  }

  /* ------------------------------------------------------------------ playlists picker */
  var menu = null;
  function closeMenu() { if (menu) { menu.remove(); menu = null; } }
  document.addEventListener("click", function (e) { if (menu && !menu.contains(e.target)) closeMenu(); }, true);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeMenu(); });
  function pickPlaylist(fn, anchor) {
    closeMenu(); menu = el("div", "mu-menu"); menu.setAttribute("role", "menu");
    if (!LIB.playlists.length) menu.appendChild(el("p", "mu-help", "Create a playlist first (card “My playlists”)."));
    LIB.playlists.forEach(function (p) { var b = el("button", null, p.name + " (" + p.items.length + ")"); b.type = "button"; b.addEventListener("click", function () { closeMenu(); fn(p.id); }); menu.appendChild(b); });
    document.body.appendChild(menu);
    var r = anchor.getBoundingClientRect(), mw = menu.offsetWidth;
    menu.style.top = Math.min(window.innerHeight - menu.offsetHeight - 8, r.bottom + 6) + "px";
    menu.style.left = Math.max(8, Math.min(window.innerWidth - mw - 8, r.right - mw)) + "px";
  }

  /* ------------------------------------------------------------------ library */
  function renderLib() {
    $("#mu-lcount").textContent = LIB.likes.length; $("#mu-pcount").textContent = LIB.playlists.length;
    var lb = $("#mu-likes"); lb.textContent = "";
    if (!LIB.likes.length) lb.appendChild(el("p", "mu-empty", "Nothing liked yet. Press the heart on a song."));
    LIB.likes.forEach(function (t) {
      lb.appendChild(trackRow(t, { actions: [
        mini("play", "Add to the queue", function () { run("add_like", { key: t.key }); }),
        mini("list", "Save in a playlist", function (ev) { pickPlaylist(function (id) { run("pl_add", { id: id, track: track(t) }); }, ev.currentTarget); }),
        mini("x", "Remove from my likes", function () { run("unlike", { key: t.key }); })] }));
    });
    var pb = $("#mu-playlists"); pb.textContent = "";
    if (!LIB.playlists.length) pb.appendChild(el("p", "mu-empty", "No playlist yet."));
    LIB.playlists.forEach(function (p) {
      var d = document.createElement("details"); d.className = "mu-pl"; if (openPl[p.id]) d.open = true;
      d.addEventListener("toggle", function () { openPl[p.id] = d.open; });
      var sm = document.createElement("summary"); sm.appendChild(el("b", null, p.name)); sm.appendChild(el("span", "mu-pill", String(p.items.length)));
      var sp = el("span", "mu-sp"); sm.appendChild(sp);
      var play = btn("Play", "play", "sm", function (ev) { ev.preventDefault(); run("add_playlist", { id: p.id }); }); play.disabled = !p.items.length; sm.appendChild(play);
      var del = mini("x", "Delete this playlist", function (ev) { ev.preventDefault(); if (confirm("Delete this playlist?")) run("pl_delete", { id: p.id }); }); sm.appendChild(del);
      d.appendChild(sm);
      if (!p.items.length) d.appendChild(el("p", "mu-empty", "Empty. Use the list button on a song to add it here."));
      p.items.forEach(function (t) {
        d.appendChild(trackRow(t, { actions: [mini("x", "Remove from this playlist", function () { run("pl_remove", { id: p.id, item: t.item }); })] }));
      });
      pb.appendChild(d);
    });
  }
  var openPl = {};
  function loadLib() {
    return fetch("/guild/" + GID + "/music/library", { credentials: "same-origin" }).then(function (r) { return r.json(); })
      .then(function (j) { LIB = j; renderLib(); }).catch(function () { });
  }

  /* ------------------------------------------------------------------ search */
  function showResults(list) {
    var box = $("#mu-results"); box.textContent = "";
    if (!list.length) { box.appendChild(el("p", "mu-empty", "No result.")); return; }
    list.forEach(function (t) {
      box.appendChild(trackRow(t, { actions: [
        btn("Add", "plus", "sm pri", function () { run("add_track", { track: track(t) }); }),
        mini("heart", "Like", function () { run("like_add", { track: track(t) }); }),
        mini("list", "Save in a playlist", function (ev) { pickPlaylist(function (id) { run("pl_add", { id: id, track: track(t) }); }, ev.currentTarget); })] }));
    });
  }
  $("#mu-form").addEventListener("submit", function (e) {
    e.preventDefault(); var q = $("#mu-q").value.trim(); if (!q) return;
    var go = $("#mu-go"); go.disabled = true; $("#mu-results").textContent = ""; $("#mu-results").appendChild(el("p", "mu-empty", "Searching…"));
    var isLink = /^https?:\/\//i.test(q);
    if (isLink) { run("add", { q: q }).then(function () { go.disabled = false; $("#mu-results").textContent = ""; $("#mu-q").value = ""; }); return; }
    post("search", { q: q }).then(function (r) { go.disabled = false; if (!r.ok) { $("#mu-results").textContent = ""; toast(r.msg, false); return; } showResults(r.results || []); });
  });
  $("#mu-addnow").addEventListener("click", function () {
    var q = $("#mu-q").value.trim(); if (!q) { toast("Type a song or paste a link.", false); return; }
    run("add", { q: q }).then(function (r) { if (r.ok) { $("#mu-q").value = ""; $("#mu-results").textContent = ""; } });
  });
  $("#mu-playlikes").addEventListener("click", function () { run("add_likes"); });
  $("#mu-plform").addEventListener("submit", function (e) {
    e.preventDefault(); var n = $("#mu-plname").value.trim(); if (!n) return;
    run("pl_create", { name: n }, true).then(function (r) { if (r.ok) $("#mu-plname").value = ""; });
  });
  document.querySelectorAll("[data-ctl]").forEach(function (b) { b.addEventListener("click", function () { ctl(b.dataset.ctl); }); });
  $("#mu-force").addEventListener("click", function () { run("forcejoin", { channel: $("#mu-chan").value }); });
  $("#mu-forceout").addEventListener("click", function () { run("forceleave"); });

  /* ------------------------------------------------------------------ polling */
  function tick() {
    if (!S || !S.now) return;
    var pos = base.pos + (base.paused ? 0 : (performance.now() - base.at) / 1000);
    if (base.dur) pos = Math.min(pos, base.dur);
    var f = $("#mu-fill"), t1 = $("#mu-t1");
    if (f) f.style.width = (base.dur ? Math.min(100, pos * 100 / base.dur) : 100) + "%";
    if (t1) t1.textContent = fmt(pos);
  }
  function refresh() {
    if (busy) return Promise.resolve(); busy = true;
    return fetch("/guild/" + GID + "/music/state", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (j) {
      busy = false; if (j.error) return;
      var key = JSON.stringify([j.enabled, j.ready, j.connected, j.visible, j.paused, j.loop, j.volume, j.channel, j.me, j.now && j.now.key, j.queue.map(function (t) { return t.key; }), j.queue_total, j.max_volume]);
      var changed = !S || S._k !== key; j._k = key; S = j;
      base = { pos: j.now ? j.now.position : 0, at: performance.now(), paused: j.paused, dur: j.now ? j.now.duration : 0 };
      if (changed) { renderPlayer(); renderQueue(); renderOwner(); }
      var lim = $("#mu-limit"); if (lim) lim.textContent = j.max_duration_min ? "Max " + j.max_duration_min + " min per song" : "";
      tick();
    }).catch(function () { busy = false; });
  }
  refresh(); loadLib();
  setInterval(function () { if (!document.hidden) refresh(); }, 2500);
  setInterval(tick, 500);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) { refresh(); loadLib(); } });
})();
