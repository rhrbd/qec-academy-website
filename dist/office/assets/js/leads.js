/* =====================================================================
   QEC website ➜ QEC portals (Dec 2026).
   Every form is saved by the QEC backend first and goes to the right people:
   demo classes and academic questions to the COO and CEO, admissions to the
   salesperson of that class, book requests to the whole sales team (the first
   one who takes it gets it). If the backend cannot be reached, the form goes
   straight to the Sales CRM as before, so no family is lost.
   ===================================================================== */
(function () {
  "use strict";
  var CRM = "https://crm.qecacademy.com/exec";
  var PHONE = "01841233235";
  var host = location.hostname.replace(/^www\./, "");
  /* follows the domain the site is opened on, so a new main domain needs no change here */
  var CORE = window.QEC_CORE || "https://student." + (/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(host) && !/github\.io$|^[\d.]+$/.test(host) ? host : "qecacademy.com") + "/api/web/";
  window.QEC_FORMS = window.QEC_FORMS || {};

  /* Public details (phone, e-mail, address, lines): IT changes them in the portal, Control Panel > Public Details.
     The page is right without this call too; it only brings a newer value. */
  document.addEventListener("DOMContentLoaded", function () {
    var L = document.querySelectorAll("[data-org]"); if (!L.length || !window.fetch) return;
    fetch(CORE + "org").then(function (r) { return r.json(); }).then(function (j) {
      var o = j && j.ok && j.org; if (!o) return;
      var tel = function (n) { var a = document.createElement("a"); a.className = "nb"; a.href = "tel:" + (n[0] === "+" ? "" : "+88") + n.replace(/[^\d+]/g, ""); a.textContent = n; return a; };
      Array.prototype.forEach.call(L, function (e) {
        var k = e.getAttribute("data-org"), v = o[k]; if (!v || !v.length) return;
        if (k === "adm") { e.textContent = ""; v.forEach(function (n) { e.appendChild(tel(n)); e.appendChild(document.createTextNode(" ")); }); }
        else if (k === "help") { e.textContent = ""; e.appendChild(tel(v)); }
        else if (k === "email") { var a = document.createElement("a"); a.className = "nb"; a.href = "mailto:" + v; a.textContent = v; e.textContent = ""; e.appendChild(a); }
        else if (e.textContent !== v) e.textContent = v;
      });
    }).catch(function () {});
  });

  function fail(msg, code) { var e = new Error(msg); e.code = code || ""; return e; }

  /* Personal admission link (?ref=<Member ID>): remembered on this device for 30 days and sent with the
     form, so the salesperson who shared the link gets the lead. */
  var REF = (function () {
    try {
      var q = new URLSearchParams(location.search).get("ref");
      if (q && /^[0-9]{4,6}$/.test(q)) { localStorage.setItem("qecRef", JSON.stringify({ id: q, t: Date.now() })); return q; }
      var s = JSON.parse(localStorage.getItem("qecRef") || "null");
      return s && Date.now() - s.t < 30 * 864e5 ? s.id : "";
    } catch (e) { return ""; }
  })();

  function call(url, payload, ms) {
    var c = window.AbortController ? new AbortController() : null, t = c && setTimeout(function () { c.abort(); }, ms);
    /* text/plain body = a "simple" request: no CORS preflight */
    return fetch(url, { method: "POST", body: JSON.stringify(payload), signal: c ? c.signal : undefined })
      .then(function (r) { return r.json().then(function (j) { clearTimeout(t); return { code: r.status, j: j }; }); });
  }
  /* one press = one request: pressing again after a slow answer sends the same number, and the backend keeps one */
  var last = { sig: "", rid: "" };
  function rid(p) {
    var sig = JSON.stringify(p);
    if (last.sig !== sig) { var a = "", i; for (i = 0; i < 24; i++) a += Math.floor(Math.random() * 36).toString(36); last = { sig: sig, rid: a }; }
    return last.rid;
  }
  function toCrm(payload) {
    return call(CRM, payload, 40000).then(function (r) { return r.j; }, function () { throw fail("Could not send right now. Please call " + PHONE + " or try again."); })
      .then(function (res) {
        if (res && res.ok) return res;
        var msg = (res && ((res.errors && res.errors[0]) || res.error)) || ("Could not send. Please call " + PHONE + ".");
        throw fail(msg, /mobile|phone/i.test(msg) ? "phone" : "");
      });
  }
  function send(p, crm) {
    if (REF) { p.ref = REF; crm.ref = REF; }
    p.rid = rid(p);
    return call(CORE + "send", p, 15000).then(function (r) {
      if (r.j && r.j.ok) return r.j;
      if (r.j && r.j.error && (r.code === 400 || r.code === 429 || r.code === 503)) throw fail(r.j.error, r.j.field || "shown");
      return toCrm(crm);
    }, function () { return toCrm(crm); });
  }

  window.QEC_FORMS.free = function (d) {
    return send({ kind: "free", name: d.student, guardian: d.guardian, phone: d.phone, grade: d["class"], mode: d.mode, course: d.course || "", request: d.request || "", slot: d.request === "Admission" ? "" : d.slot || "", gmail: d.gmail || "", ver: d.version || "", website: d.website || "" },
      { kind: "free", name: d.student, guardian: d.guardian, phone: d.phone, grade: d["class"], mode: d.mode, course: d.course || "", message: (d.request ? "Request: " + d.request : "") + (d.version ? " | Version: " + d.version : ""), website: d.website || "" })
      .then(function (r) {
        var w = document.getElementById("free-when");
        if (w) w.textContent = r.slot ? "Your free class: " + dayText(r.slot.d) + ", " + t12(r.slot.s) + "." : r.full ? "That class has just filled up. We call you to fix another day." : "";
        var pg = document.getElementById("free-page"), ok = /^https:\/\/student\.[a-z0-9.-]+\/(spin|trial)\/[0-9a-f]{32}$/.test(r.page || "");
        if (pg) { pg.hidden = !ok; if (ok) { pg.href = r.page; if (w) w.textContent = "Registered. Open your child's own page: check the version, class time and Gmail there. The Join button comes on the same page. Keep the link."; } }
        slots(); return r;
      });
  };
  window.QEC_FORMS.contact = function (d) {
    return send({ kind: "contact", name: d.name, phone: d.phone, topic: d.topic || "other", message: d.message || "", website: d.website || "" },
      { kind: "contact", name: d.name, phone: d.phone, message: "Topic: " + (d.topic || "-") + " | " + (d.message || ""), website: d.website || "" });
  };
  window.QEC_FORMS.book = function (d) {
    return send({ kind: "book", name: d.name, phone: d.phone, grade: d["class"] || "", books: d.books, copies: d.copies || 1, area: d.area || "", message: d.message || "", website: d.website || "" },
      { kind: "contact", name: d.name, phone: d.phone, grade: d["class"] || "", message: "Topic: book | " + d.books + " x " + (d.copies || 1) + " | " + (d.area || "") + " | " + (d.message || ""), website: d.website || "" });
  };

  /* open demo classes: the family can choose a day when the office has planned one for that class */
  var OPEN = [], AUTO = []; /* AUTO: classes where the registration gives the family an own page at once */
  function dayText(d) { var x = new Date(d + "T00:00:00Z"); return ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][x.getUTCDay()] + ", " + x.getUTCDate() + " " + ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][x.getUTCMonth()]; }
  function t12(t) { var h = +t.slice(0, 2); return (h % 12 || 12) + t.slice(2) + (h < 12 ? " AM" : " PM"); }
  function draw() {
    var f = document.getElementById("free-form"), box = document.getElementById("slot-field"); if (!f || !box) return;
    var s = f.querySelector('[name="slot"]'), c = f.querySelector('[name="class"]').value, m = f.querySelector('[name="mode"]').value, adm = f.querySelector('[name="request"]').value === "Admission", keep = s.value;
    var L = adm ? [] : OPEN.filter(function (x) { return x.c === c && (m === "offline") === (x.m === "Offline"); });
    s.innerHTML = '<option value="">Call Me to Fix a Day</option>'; L.forEach(function (x) { var o = document.createElement("option"); o.value = x.id; o.textContent = dayText(x.d) + ", " + t12(x.s) + " to " + t12(x.e) + (x.v ? " (" + x.v + ")" : ""); s.appendChild(o); });
    s.value = L.some(function (x) { return String(x.id) === keep; }) ? keep : ""; box.hidden = !L.length;
    var gm = document.getElementById("gmail-field"); if (gm) gm.hidden = adm || m === "offline";
  }
  function slots() {
    if (!document.getElementById("slot-field")) return;
    fetch(CORE + "options").then(function (r) { return r.json(); }).then(function (j) { OPEN = (j && j.ok && j.slots) || []; AUTO = (j && j.ok && j.auto) || []; draw(); }).catch(function () {});
  }

  /* free-class.html?class=5&course=Pre-Cadet%20Builder ➜ pre-fill the form */
  document.addEventListener("DOMContentLoaded", function () {
    var f = document.getElementById("free-form");
    if (!f) return;
    f.addEventListener("change", draw); f.addEventListener("reset", function () { setTimeout(draw, 0); }); setTimeout(slots, 0);
    var q; try { q = new URLSearchParams(location.search); } catch (e) { return; }
    var c = q.get("class"), co = q.get("course");
    if (c) {
      var v = /^\d+$/.test(c) ? "Class " + c : c, s = f.querySelector('[name="class"]');
      for (var i = 0; s && i < s.options.length; i++) if (s.options[i].value === v) s.value = v;
    }
    if (co) {
      var h = f.querySelector('[name="course"]'); if (h) h.value = co.slice(0, 80);
      var r = f.querySelector('[name="request"]'); if (r) r.value = "Admission";
    }
    draw();
  });

  /* careers.html: the open positions come from the Admin Portal (Recruitment > Positions & Requirements) */
  function make(t, c, x) { var d = document.createElement(t); if (c) d.className = c; if (x) d.textContent = x; return d; }
  function longDay(d) { return dayText(d) + " " + d.slice(0, 4); }
  function careers() {
    var box = document.getElementById("job-list"), sec = document.getElementById("apply"), pick = document.getElementById("j-post"); if (!box || !window.fetch) return;
    fetch(CORE + "jobs").then(function (r) { return r.json(); }).then(function (j) {
      if (!j || !j.ok) throw fail("x"); box.textContent = ""; var L = j.items || [], mail = /^[a-z.-]+@[a-z0-9.-]+$/.test(j.mail) ? j.mail : "recruit@qecacademy.com";
      if (!L.length) { var n = make("div", "panel job-none"); n.appendChild(make("h3", "", "No Position Is Open Right Now")); n.appendChild(make("p", "muted mb-0", "New positions are shown on this page. Please look again later.")); box.appendChild(n); return; }
      L.forEach(function (p) {
        var c = make("article", "panel job"), chips = make("div", "chips"), go = make("div", "job-go"), form = make("a", "btn btn-amber", "Apply With the Form"), em = make("a", "btn btn-ghost", "Apply by E-mail"), o = make("option", "", p.t);
        c.appendChild(make("h3", "", p.t)); [p.kind, p.place, p.seats ? p.seats + (p.seats === 1 ? " Position" : " Positions") : "", p.pay].forEach(function (x) { if (x) chips.appendChild(make("span", "chip", x)); }); if (p.until) chips.appendChild(make("span", "chip chip-amber", "Apply Before the End of " + longDay(p.until))); if (chips.firstChild) c.appendChild(chips);
        if (p.about) c.appendChild(make("p", "job-about", p.about));
        if (p.needs.length) { c.appendChild(make("h4", "", "What You Need")); var u = make("ul", "ticks"); p.needs.forEach(function (x) { u.appendChild(make("li", "", x.t + (x.must ? "" : " (helpful)"))); }); c.appendChild(u); }
        o.value = p.id; pick.appendChild(o); form.href = "#apply"; form.addEventListener("click", function () { pick.value = p.id; pick.dispatchEvent(new Event("change", { bubbles: true })); });
        em.href = "mailto:" + mail + "?subject=" + encodeURIComponent("Application: " + p.t) + "&body=" + encodeURIComponent("Position: " + p.t + "\nFull name: \nMobile number: \nStudy: \nYears of experience: \n\nI have attached my CV (PDF or Word).");
        go.appendChild(form); go.appendChild(em); c.appendChild(go); box.appendChild(c);
      });
      if (L.length === 1) pick.value = L[0].id; var m = document.getElementById("job-mail"); m.href = "mailto:" + mail; m.textContent = mail; sec.hidden = false; if (location.hash === "#apply") sec.scrollIntoView();
    }).catch(function () { box.textContent = ""; box.appendChild(make("p", "", "The open positions could not be loaded. Please open this page again, or call " + PHONE + ".")); });
  }
  window.QEC_FORMS.job = function (d) {
    var f = d.cv, w = document.getElementById("job-wait");
    if (!f || !f.size || !/\.(pdf|docx?)$/i.test(f.name)) throw fail("Attach your CV as a PDF or a Word file.", "cv"); if (f.size > 5e6) throw fail("The CV can have at most 5 MB.", "cv");
    if (w) w.textContent = "Sending your CV. Please keep this page open.";
    return new Promise(function (ok, no) { var r = new FileReader(); r.onload = function () { ok(String(r.result).split(",")[1] || ""); }; r.onerror = function () { no(fail("This file could not be read. Choose it again.", "cv")); }; r.readAsDataURL(f); }).then(function (cv) {
      var p = { post: d.post, name: d.name, phone: d.phone, email: d.email, study: d.study, years: d.years || "", area: d.area || "", work: d.work || "", message: d.message || "", cvname: f.name, website: d.website || "" }; p.rid = rid([p, f.size, f.lastModified]); p.cv = cv;
      return call(CORE + "apply", p, 180000).then(function (r) { if (r.j && r.j.ok) return r.j; throw fail((r.j && r.j.error) || "Could not send. Please try again.", (r.j && r.j.field) || ""); }, function () { throw fail("Could not send right now. Please try again, or send your CV to recruit@qecacademy.com."); });
    }).then(function (r) { if (w) w.textContent = ""; return r; }, function (e) { if (w) w.textContent = ""; throw e; });
  };

  /* People of QEC (People & Access in the Admin Portal): a verified teacher or salesperson is shown with the own QEC address,
     a new person of the office appears in the organogram, and somebody who left disappears. Without an answer the page stays as it is. */
  function teacherMail() {
    var boxes = [].slice.call(document.querySelectorAll("[data-teacher]")), people = [].slice.call(document.querySelectorAll("[data-person]"));
    if (!(boxes.length || people.length) || !window.fetch) return;
    var skip = /^(md|mohammad|mohammed|muhammad|mst|mosammat|sk|sheikh|dr|mr|mrs|ms|miss|engr)$/, okA = /^[a-z][a-z.-]*@[a-z0-9.-]+$/;
    var key = function (n) { var w = n.toLowerCase().split(/[^a-z]+/).filter(Boolean), r = w.filter(function (x) { return !skip.test(x); }); return (r.length ? r : w).slice(0, 5).join("."); };
    var put = function (link, a) {
      link.href = "mailto:" + a; link.textContent = ""; var p = a.split("@");
      link.appendChild(document.createTextNode(p[0] + "@")); link.appendChild(document.createElement("wbr")); link.appendChild(document.createTextNode(p[1]));
    };
    var el = function (t, c, x) { var d = document.createElement(t); d.className = c; if (x) d.textContent = x; return d; };
    fetch(CORE + "teachers").then(function (r) { return r.json(); }).then(function (j) {
      boxes.forEach(function (box) {
        var link = box.querySelector('a[href^="mailto:"]'), k = key(box.getAttribute("data-teacher")), m = (j.items || []).filter(function (x) { return x.n === k; });
        if (link && m.length === 1 && okA.test(m[0].a)) put(link, m[0].a);
      });
      var there = people.map(function (p) { return key(p.getAttribute("data-person")); });
      people.forEach(function (p, i) { if ((j.off || []).indexOf(there[i]) >= 0) p.hidden = true; });
      (j.add || []).forEach(function (x) {
        var dep = document.querySelector('[data-dept="' + String(x.d).replace(/[^a-z-]/g, "") + '"] .org-people'), w = String(x.name || "").split(/\s+/).filter(function (z) { return z && !skip.test(z.toLowerCase().replace(/\W/g, "")); });
        if (!dep || there.indexOf(x.n) >= 0 || !w.length || !okA.test(x.a)) return;
        there.push(x.n); var c = el("div", "org-p"), t = el("div", "tcard tcard-staff k-staff"), av = el("span", "tav k-staff"), b = el("span", "tcard-txt"), a = el("a", "tmail"), like = dep.querySelector('a[href^="mailto:"]');
        av.setAttribute("aria-hidden", "true"); av.appendChild(el("i", "", (w[0][0] + (w.length > 1 ? w[w.length - 1][0] : "")).toUpperCase()));
        b.appendChild(el("h4", "tcard-name", x.name)); b.appendChild(el("span", "tcard-role", x.t)); t.appendChild(av); t.appendChild(b); if (like) a.className = like.className; put(a, x.a); c.appendChild(t); c.appendChild(a); dep.appendChild(c);
      });
    }).catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { teacherMail(); careers(); }); else { teacherMail(); careers(); }
})();
