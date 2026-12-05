/* =====================================================================
   QEC website ➜ CRM (launch edition, Dec 2026).
   The "Book a Free Class / Apply" and "Contact" forms send real inquiries
   to the QEC CRM (Google Apps Script web app). Each one becomes a lead for
   the salesperson who handles that class; the team calls back the same day.
   ===================================================================== */
(function () {
  "use strict";
  var ENDPOINT = "https://script.google.com/macros/s/AKfycbyiU8s2-_CFezMKQaLtOLmHBuq9DOD8vQejOp1P-yAnkgAWZGuMnGjgyfxEI7VyxLEGsQ/exec";
  var PHONE = "01841233235";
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

  function send(payload) {
    if (REF && payload && !payload.ref) payload.ref = REF;
    /* text/plain body = a "simple" request: no CORS preflight; Apps Script answers with JSON */
    return fetch(ENDPOINT, { method: "POST", body: JSON.stringify(payload) })
      .then(function (r) { return r.json(); }, function () { throw fail("Could not send right now. Please call " + PHONE + " or try again."); })
      .then(function (res) {
        if (res && res.ok) return res;
        var msg = (res && ((res.errors && res.errors[0]) || res.error)) || ("Could not send. Please call " + PHONE + ".");
        throw fail(msg, /mobile|phone/i.test(msg) ? "phone" : "");
      });
  }

  window.QEC_FORMS.free = function (d) {
    return send({ kind: "free", name: d.student, guardian: d.guardian, phone: d.phone, grade: d["class"], mode: d.mode,
      course: d.course || "", message: d.request ? "Request: " + d.request : "", website: d.website || "" });
  };
  window.QEC_FORMS.contact = function (d) {
    return send({ kind: "contact", name: d.name, phone: d.phone, message: "Topic: " + (d.topic || "-") + " | " + (d.message || ""), website: d.website || "" });
  };

  /* free-class.html?class=5&course=Pre-Cadet%20Builder ➜ pre-fill the form */
  document.addEventListener("DOMContentLoaded", function () {
    var f = document.getElementById("free-form");
    if (!f) return;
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
  });
})();
