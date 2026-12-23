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
  var CRM = "https://script.google.com/macros/s/AKfycbyiU8s2-_CFezMKQaLtOLmHBuq9DOD8vQejOp1P-yAnkgAWZGuMnGjgyfxEI7VyxLEGsQ/exec";
  var PHONE = "01841233235";
  var host = location.hostname.replace(/^www\./, "");
  /* follows the domain the site is opened on, so a new main domain needs no change here */
  var CORE = window.QEC_CORE || "https://student." + (/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(host) && !/github\.io$|^[\d.]+$/.test(host) ? host : "qecacademy.com") + "/api/web/";
  window.QEC_FORMS = window.QEC_FORMS || {};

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
    return send({ kind: "free", name: d.student, guardian: d.guardian, phone: d.phone, grade: d["class"], mode: d.mode, course: d.course || "", request: d.request || "", slot: d.request === "Admission" ? "" : d.slot || "", website: d.website || "" },
      { kind: "free", name: d.student, guardian: d.guardian, phone: d.phone, grade: d["class"], mode: d.mode, course: d.course || "", message: d.request ? "Request: " + d.request : "", website: d.website || "" })
      .then(function (r) {
        var w = document.getElementById("free-when");
        if (w) w.textContent = r.slot ? "Your free class: " + dayText(r.slot.d) + ", " + t12(r.slot.s) + "." : r.full ? "That class has just filled up. We call you to fix another day." : "";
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
  var OPEN = [];
  function dayText(d) { var x = new Date(d + "T00:00:00Z"); return ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][x.getUTCDay()] + ", " + x.getUTCDate() + " " + ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][x.getUTCMonth()]; }
  function t12(t) { var h = +t.slice(0, 2); return (h % 12 || 12) + t.slice(2) + (h < 12 ? " AM" : " PM"); }
  function draw() {
    var f = document.getElementById("free-form"), box = document.getElementById("slot-field"); if (!f || !box) return;
    var s = f.querySelector('[name="slot"]'), c = f.querySelector('[name="class"]').value, m = f.querySelector('[name="mode"]').value, adm = f.querySelector('[name="request"]').value === "Admission", keep = s.value;
    var L = adm ? [] : OPEN.filter(function (x) { return x.c === c && (m === "offline") === (x.m === "Offline"); });
    s.innerHTML = '<option value="">Call Me To Fix A Day</option>'; L.forEach(function (x) { var o = document.createElement("option"); o.value = x.id; o.textContent = dayText(x.d) + ", " + t12(x.s) + " to " + t12(x.e) + (x.v ? " (" + x.v + ")" : ""); s.appendChild(o); });
    s.value = L.some(function (x) { return String(x.id) === keep; }) ? keep : ""; box.hidden = !L.length;
  }
  function slots() {
    if (!document.getElementById("slot-field")) return;
    fetch(CORE + "options").then(function (r) { return r.json(); }).then(function (j) { OPEN = (j && j.ok && j.slots) || []; draw(); }).catch(function () {});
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
})();
