/* Dashboard assistant (Lune): chat, personalities, suggestions, actions that need a click on Confirm. */
(function () {
  "use strict";
  var root = document.getElementById("asst");
  if (!root) return;
  var gid = root.dataset.gid, csrf = root.dataset.csrf, level = +root.dataset.level;
  var personas = root.dataset.personas.split(","), feats = root.dataset.feats.split(",").filter(Boolean);
  var lang = document.documentElement.lang === "fr" ? "fr" : "en";
  var $ = function (id) { return document.getElementById(id); };
  var msgs = $("msgs"), input = $("asst-input"), form = $("asst-form"), welcome = $("welcome");
  var history = [], busy = false, persona = "assistant";

  var T = {
    fr: {
      assistant: ["Assistant", "Assistante générale"], support: ["Support", "Questions fréquentes"], moderator: ["Modérateur", "Aide la modération"],
      ph: "Écris ton message ici…", confirm: "Confirmer", cancel: "Annuler", done: "Fait ✅", cancelled: "Annulé.", left: " question(s) restante(s) aujourd'hui",
      err: {
        disabled: "L'assistant est désactivé sur ce serveur.", not_configured: "L'assistant n'est pas encore configuré (clé Gemini manquante).",
        limit: "Tu as atteint ta limite de questions pour aujourd'hui. Reviens demain 🌙", slow: "Doucement, attends une seconde avant ta prochaine question.",
        busy: "L'IA est très sollicitée en ce moment. Réessaie dans quelques secondes.", blocked: "Je ne peux pas répondre à ça. Essaie autre chose !",
        key: "La clé Gemini est invalide. Un fondateur doit la vérifier.", model: "Le nom du modèle IA n'est pas valide. Un fondateur doit le vérifier.",
        empty: "Je n'ai pas trouvé de réponse, peux-tu reformuler ?", expired: "Cette action a expiré, redemande-la.", forbidden: "Tu n'as pas le droit de faire ça.",
        invalid: "Impossible d'exécuter cette action (informations invalides).", failed: "L'action a échoué (permissions du bot ?).", csrf: "Session expirée, recharge la page.",
        net: "Problème de connexion. Réessaie."
      },
      hi: "Bonjour ! Pose-moi ta question.",
      s: {
        about: "Que peux-tu faire ?", summary: "Résume ce texte : ", translate: "Traduis en anglais : ", announce: "Écris une annonce pour : ", embed: "Crée un embed d'annonce pour : ",
        tickets: "Résume les tickets ouverts", todo: "Qu'est-ce qui demande mon attention ?", analyze: "Analyse ce message suspect : ", reports: "Résume les signalements ouverts",
        apply: "Comment postuler dans l'équipe ?", ticket: "Comment ouvrir un ticket ?", rules: "Quelles sont les règles du serveur ?", help: "Comment obtenir de l'aide ?",
        draft: "Prépare un brouillon de devlog : "
      }
    },
    en: {
      assistant: ["Assistant", "General help"], support: ["Support", "Frequent questions"], moderator: ["Moderator", "Helps the moderation"],
      ph: "Type your message here…", confirm: "Confirm", cancel: "Cancel", done: "Done ✅", cancelled: "Cancelled.", left: " question(s) left today",
      err: {
        disabled: "The assistant is turned off on this server.", not_configured: "The assistant is not set up yet (Gemini key missing).",
        limit: "You reached your question limit for today. Come back tomorrow 🌙", slow: "Easy, wait a second before your next question.",
        busy: "The AI is very busy right now. Try again in a few seconds.", blocked: "I can't answer that one. Try something else!",
        key: "The Gemini key is invalid. A founder must check it.", model: "The AI model name is not valid. A founder must check it.",
        empty: "I could not find an answer, can you rephrase?", expired: "This action expired, ask for it again.", forbidden: "You are not allowed to do that.",
        invalid: "This action cannot be run (invalid information).", failed: "The action failed (bot permissions?).", csrf: "Session expired, reload the page.",
        net: "Connection problem. Please try again."
      },
      hi: "Hello! Ask me anything.",
      s: {
        about: "What can you do?", summary: "Summarize this text: ", translate: "Translate into French: ", announce: "Write an announcement about: ", embed: "Create an announcement embed about: ",
        tickets: "Summarize the open tickets", todo: "What needs my attention?", analyze: "Analyze this suspicious message: ", reports: "Summarize the open reports",
        apply: "How do I apply to join the team?", ticket: "How do I open a ticket?", rules: "What are the server rules?", help: "How can I get help?",
        draft: "Prepare a devlog draft: "
      }
    }
  }[lang];

  function suggestions() {
    var has = function (f) { return feats.indexOf(f) > -1; }, s = T.s, out = [];
    if (persona === "support") {
      out = [["send", s.apply], ["send", s.ticket], ["send", s.rules], ["send", s.help]];
    } else if (persona === "moderator") {
      if (has("moderation")) out.push(["fill", s.analyze]);
      if (has("summary")) { out.push(["send", s.tickets]); out.push(["send", s.reports]); }
      out.push(["send", s.todo]); out.push(["send", s.about]);
    } else {
      if (has("summary")) out.push(["fill", s.summary]);
      if (has("translate")) out.push(["fill", s.translate]);
      if (has("content") && level >= 2) { out.push(["fill", s.announce]); out.push(["fill", s.draft]); }
      if (has("embeds") && level >= 2) out.push(["fill", s.embed]);
      if (level >= 1 && has("summary")) out.push(["send", s.tickets]);
      out.push(["send", s.about]);
    }
    return out.slice(0, 8);
  }
  function renderSuggestions() {
    var s = suggestions(), b = $("bubbles"), c = $("chips");
    b.innerHTML = c.innerHTML = "";
    s.forEach(function (x, i) {
      var btn = document.createElement("button"); btn.type = "button"; btn.textContent = x[1].replace(/:\s*$/, x[0] === "fill" ? "…" : "");
      btn.className = i < 4 ? "bub" : "chipb";
      btn.addEventListener("click", function () { if (x[0] === "fill") { input.value = x[1]; input.focus(); } else send(x[1]); });
      (i < 4 ? b : c).appendChild(btn);
    });
  }
  function setPersona(p, remember) {
    if (personas.indexOf(p) < 0) p = personas[0];
    persona = p;
    $("plabel").textContent = T[p][0]; $("asst-sub").textContent = T[p][1];
    Array.prototype.forEach.call($("pmenu").querySelectorAll("button"), function (b) {
      var k = b.dataset.p; b.querySelector("b").textContent = T[k][0]; b.querySelector("span").textContent = T[k][1]; b.classList.toggle("on", k === p);
    });
    if (remember) { try { localStorage.setItem("lune_persona", p); } catch (e) {} history = []; }
    renderSuggestions();
  }
  var saved = null; try { saved = localStorage.getItem("lune_persona"); } catch (e) {}
  input.placeholder = T.ph;
  setPersona(saved || "assistant", false);
  if (personas.length < 2) $("pbtn").style.display = "none";

  var pbtn = $("pbtn"), pmenu = $("pmenu");
  pbtn.addEventListener("click", function (e) { e.stopPropagation(); var o = pmenu.hidden; pmenu.hidden = !o; pbtn.setAttribute("aria-expanded", o ? "true" : "false"); });
  pmenu.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { setPersona(b.dataset.p, true); pmenu.hidden = true; } });
  document.addEventListener("click", function () { pmenu.hidden = true; });

  function md(text) {
    var e = document.createElement("div"); e.textContent = text;
    return e.innerHTML.replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>").replace(/`([^`\n]+)`/g, "<code>$1</code>");
  }
  function add(cls, html) {
    welcome.style.display = "none";
    var d = document.createElement("div"); d.className = "m " + cls; d.innerHTML = html; msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight; return d;
  }
  function post(url, data) {
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF": csrf }, body: JSON.stringify(data), credentials: "same-origin" })
      .then(function (r) { return r.json(); });
  }
  function actionCard(a) {
    welcome.style.display = "none";
    var d = document.createElement("div"); d.className = "act";
    var title = document.createElement("b"); title.textContent = a.title;
    var pre = document.createElement("pre"); pre.textContent = a.detail;
    var row = document.createElement("div"); row.className = "row2";
    var ok = document.createElement("button"); ok.type = "button"; ok.className = "btn sm"; ok.textContent = T.confirm;
    var no = document.createElement("button"); no.type = "button"; no.className = "btn ghost sm"; no.textContent = T.cancel;
    row.appendChild(ok); row.appendChild(no); d.appendChild(title); d.appendChild(pre); d.appendChild(row); msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight;
    function resolve(yes) {
      ok.disabled = no.disabled = true;
      post("/guild/" + gid + "/assistant/confirm", { token: a.token, ok: yes }).then(function (r) {
        row.remove();
        var p = document.createElement("div");
        if (r.done === "ok") {
          p.className = "done"; p.textContent = T.done + " " + (r.result || "");
          if (r.link) { var l = document.createElement("a"); l.href = r.link; if (r.link.indexOf("http") === 0) l.target = "_blank"; l.rel = "noopener"; l.textContent = " →"; p.appendChild(l); }
        } else if (r.done === "cancelled") { p.textContent = T.cancelled; }
        else { p.textContent = T.err[r.error] || T.err.failed; }
        d.appendChild(p);
      }).catch(function () { row.remove(); var p = document.createElement("div"); p.textContent = T.err.net; d.appendChild(p); });
    }
    ok.addEventListener("click", function () { resolve(true); }); no.addEventListener("click", function () { resolve(false); });
  }
  function send(text) {
    text = (text || "").trim(); if (!text || busy) return;
    busy = true; $("asst-form").querySelector(".send").disabled = true; input.value = "";
    add("u", md(text));
    var wait = add("a", '<span class="typing"><i></i><i></i><i></i></span>');
    post("/guild/" + gid + "/assistant/chat", { message: text, persona: persona, history: history }).then(function (r) {
      wait.remove();
      if (r.error) { add("a err", md(T.err[r.error] || T.err.busy)); return; }
      add("a", md(r.reply));
      history.push({ r: "user", t: text }, { r: "model", t: r.reply }); history = history.slice(-8);
      if (r.action) actionCard(r.action);
      $("asst-foot").textContent = r.left != null ? r.left + T.left : "";
    }).catch(function () { wait.remove(); add("a err", md(T.err.net)); })
      .then(function () { busy = false; $("asst-form").querySelector(".send").disabled = false; input.focus(); });
  }
  form.addEventListener("submit", function (e) { e.preventDefault(); send(input.value); });
})();
