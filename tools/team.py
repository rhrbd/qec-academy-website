"""
Teacher & staff pages for the public site, generated from _src/data/team.json.

team.json is the single source of truth for every teacher/staff block on qecacademy.com.
It holds PUBLIC fields only (name, title, subjects, classes taught, office address). Never add phone
numbers, private e-mails, Staff IDs or PINs here: everything in this file is published.
"mail" is the part before @ of a QEC office address ("ceo"); "domain" gives the rest, so a new domain
is one change. Teachers without a "mail" of their own are reached through "faculty_mail".

Outputs (all in the www app):
  teachers.html                 Faculty directory with filters + organogram
  teacher-<slug>.html           One profile per faculty member
Markers replaced inside other www pages:
  <!--#team:home-->             Homepage "Meet Your Teachers" band
  <!--#team:about-->            About page teacher grid + organogram
  {{team.faculty}}              Number of faculty members
  {{team.subjects}}             Number of distinct subjects taught
"""
import html
import json
import pathlib
import re
from urllib.parse import quote

SUBJECT_ORDER = ["Bangla", "English", "Math", "Science", "Social Science", "ICT"]
SUBJECT_LABEL = {"Math": "Mathematics"}
SUBJECT_KEY = {"Bangla": "bn", "English": "en", "Math": "ma", "Science": "sc", "Social Science": "ss", "ICT": "ict"}
CLASS_ORDER = ["Class 4", "Class 5", "Class 6"]
CLASS_TRACK = {"Class 4": "Pre-Cadet", "Class 5": "Pre-Cadet", "Class 6": "Cadet College Admission"}
VERSION = {"BV": "Bangla Version", "EV": "English Version"}

ICON = {
    "bn": '<path d="M4 19V6a2 2 0 0 1 2-2h12v15H6a2 2 0 0 0-2 2zm0 0a2 2 0 0 0 2 2h12"/><path d="M9 8h5M9 11h3"/>',
    "en": '<path d="M4 20l5-14h2l5 14M6.5 14h7"/><path d="M17 9h4M19 7v4"/>',
    "ma": '<path d="M5 5h6M8 2v6M14 5h5M5 16l4 4M9 16l-4 4M14 17h5M14 20h5"/>',
    "sc": '<path d="M9 3h6M10 3v6L5 18a2 2 0 0 0 1.7 3h10.6A2 2 0 0 0 19 18l-5-9V3"/><path d="M7.5 14h9"/>',
    "ss": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    "ict": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
}
DEPT_ICON = {
    "leadership": '<path d="M3 7l4 4 5-7 5 7 4-4-2 12H5z"/>',
    "operations": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
    "academics": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/>',
    "student-success": '<path d="M12 3l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.4 6.8 19.1l1-5.8L3.5 9.2l5.9-.9z"/>',
    "admissions": '<path d="M4 4h16v16H4z"/><path d="M8 9h8M8 13h8M8 17h5"/>',
    "technology": '<path d="M8 9l-4 3 4 3M16 9l4 3-4 3M13 6l-2 12"/>',
}

e = html.escape


def load(src):
    data = json.loads((src / "data" / "team.json").read_text(encoding="utf-8"))
    seen = set()
    for p in data["people"]:
        for k in ("name", "slug", "group"):
            if not p.get(k):
                raise SystemExit(f"ERROR: team.json person missing {k}: {p}")
        if not re.fullmatch(r"[a-z0-9-]+", p["slug"]) or p["slug"] in seen:
            raise SystemExit(f"ERROR: team.json bad or duplicate slug {p['slug']}")
        seen.add(p["slug"])
        for banned in ("phone", "email", "pin", "whatsapp", "id"):
            if banned in p:
                raise SystemExit(f"ERROR: team.json must not contain private field '{banned}' ({p['name']})")
        m = p.get("mail") or (data.get("faculty_mail") if p["group"] == "faculty" else "")
        if m and not re.fullmatch(r"[a-z][a-z.-]{1,29}", m):  # office names only: a number would be a Staff ID
            raise SystemExit(f"ERROR: team.json: '{m}' is not a public office address ({p['name']})")
        p["own_mail"] = bool(p.get("mail"))
        p["addr"] = f"{m}@{data['domain']}" if m else ""
        p.setdefault("subjects", [])
        p.setdefault("batches", [])
        p["subjects"] = sorted(set(p["subjects"]) | {s for b in p["batches"] for s in b["subjects"]},
                               key=lambda s: SUBJECT_ORDER.index(s) if s in SUBJECT_ORDER else 99)
        p["classes"] = sorted({b["class"] for b in p["batches"]}, key=lambda c: CLASS_ORDER.index(c) if c in CLASS_ORDER else 99)
        p["versions"] = sorted({b["version"] for b in p["batches"]})
        p["shifts"] = sorted({b["shift"] for b in p["batches"]})
        p["key"] = SUBJECT_KEY.get(p["subjects"][0], "ma") if p["subjects"] else "staff"
    return data


def faculty(data):
    return [p for p in data["people"] if p["group"] == "faculty"]


def initials(name):
    words = [w for w in re.split(r"\s+", name.replace("Md.", "").strip()) if w]
    return (words[0][0] + (words[-1][0] if len(words) > 1 else "")).upper()


def first_name(name):
    words = [w for w in name.replace("Md.", "").split() if w]
    return words[0] if words else name


def subj(s):
    return SUBJECT_LABEL.get(s, s)


def headline(p):
    if p["group"] != "faculty":
        return p.get("title", "")
    subs = [subj(s) for s in p["subjects"]]
    core = subs[0] if len(subs) == 1 else ", ".join(subs[:-1]) + " & " + subs[-1]
    return core + " Teacher"


def class_span(p):
    nums = [c.split()[-1] for c in p["classes"]]
    if not nums:
        return ""
    if len(nums) == 1:
        return "Class " + nums[0]
    return "Class " + nums[0] + "–" + nums[-1] if len(nums) == 3 else "Class " + " & ".join(nums)


def avatar(p, cls="tav"):
    return f'<span class="{cls} k-{p["key"]}" aria-hidden="true"><i>{e(initials(p["name"]))}</i></span>'


def subj_chips(subjects):
    """One mini chip per subject, each in its own subject colour."""
    return "".join(f'<span class="mini k-{SUBJECT_KEY.get(x, "ma")}">{e(subj(x))}</span>' for x in subjects)


def chips(items, kind="chip"):
    return "".join(f'<span class="{kind}">{e(x)}</span>' for x in items)


def card(p, level="h3"):
    combos = sorted({f'{b["class"]}/{b["version"]}/{s}' for b in p["batches"] for s in b["subjects"]})
    data_attr = (f' data-batches="{e("|".join(combos))}" data-subjects="{e("|".join(p["subjects"]))}"'
                 f' data-name="{e(p["name"].lower())}"')
    badge = f'<span class="tcard-badge">{e(p["title"])}</span>' if p.get("title") else ""
    return (f'<a class="tcard k-{p["key"]}" href="teacher-{p["slug"]}.html"{data_attr} data-tilt>'
            f'<span class="tcard-glow" aria-hidden="true"></span>{avatar(p)}'
            f'<{level} class="tcard-name">{e(p["name"])}</{level}>'
            f'<span class="tcard-role">{e(headline(p))}</span>{badge}'
            f'<span class="tcard-meta">{e(class_span(p))}'
            f'{" · " + e(" & ".join(p["versions"])) if p["versions"] else ""}</span>'
            f'<span class="tcard-subs">{subj_chips(p["subjects"])}</span>'
            f'<span class="tcard-go">View Profile <span class="ar" aria-hidden="true">›</span></span></a>')


def mail_link(addr, cls="tmail", who=""):
    """An office address as a link. Written as character codes, so simple address collectors do not find it."""
    if not addr:
        return ""
    code = lambda s: "".join(f"&#{ord(c)};" for c in s)
    subject = "?subject=" + quote(f"For {who}") if who else ""
    name, dom = addr.split("@")
    return f'<a class="{cls}" href="{code("mailto:" + addr)}{e(subject)}">{code(name + "@")}<wbr>{code(dom)}</a>'


def staff_card(p):
    also = f'<span class="tcard-meta">{e(p["also"])}</span>' if p.get("also") else ""
    link_open, link_close = ("<div class=\"tcard tcard-staff k-staff\">", "</div>")
    if p["group"] == "faculty":
        link_open, link_close = (f'<a class="tcard tcard-staff k-{p["key"]}" href="teacher-{p["slug"]}.html">', "</a>")
    own = f' data-teacher="{e(p["name"])}"' if p.get("dept") == "admissions" else ""  # shows the person's own address once the portal knows it
    return (f'<div class="org-p" data-person="{e(p["name"])}"{own}>' + link_open + avatar(p) + f'<span class="tcard-txt"><h4 class="tcard-name">{e(p["name"])}</h4>'
            f'<span class="tcard-role">{e(p.get("title") or headline(p))}</span>{also}</span>' + link_close + mail_link(p["addr"] if p["own_mail"] else "") + '</div>')


def organogram(data):
    people = data["people"]
    depts = {d["key"]: d["name"] for d in data["departments"]}
    by = {k: [] for k in depts}
    for p in people:
        if p["group"] == "faculty":
            by["academics"].append(p)
        if p.get("dept") and p.get("dept") != "academics":
            by[p["dept"]].append(p)
    lead = sorted(by.get("leadership", []), key=lambda p: p.get("rank", 99))
    lead_html = "".join(staff_card(p) for p in lead) or '<div class="tcard tcard-staff k-staff"><h4 class="tcard-name">QEC Management</h4></div>'
    cols = []
    for key in ("operations", "academics", "student-success", "admissions", "technology"):
        members = by.get(key, [])
        if not members:
            continue
        if key == "academics":
            counts = {}
            for p in members:
                for s in p["subjects"]:
                    counts[s] = counts.get(s, 0) + 1
            body = (f'<p class="org-count"><b>{len(members)}</b> teachers</p><ul class="org-subjects">' +
                    "".join(f'<li><span class="dot k-{SUBJECT_KEY.get(s, "ma")}"></span>{e(subj(s))}<b>{n}</b></li>'
                            for s, n in sorted(counts.items(), key=lambda kv: SUBJECT_ORDER.index(kv[0]) if kv[0] in SUBJECT_ORDER else 99)) +
                    '</ul><a class="org-link" href="teachers.html">Meet the Faculty <span class="ar" aria-hidden="true">›</span></a>' +
                    (f'<p class="org-write">Write to any teacher {mail_link(data["faculty_mail"] + "@" + data["domain"])}</p>' if data.get("faculty_mail") else ""))
        else:
            body = '<div class="org-people">' + "".join(staff_card(p) for p in members) + "</div>"
        cols.append(f'<div class="org-dept d-{key}" data-dept="{key}" data-reveal><div class="org-dh"><svg viewBox="0 0 24 24" aria-hidden="true">{DEPT_ICON[key]}</svg>'
                    f'<h3>{e(depts[key])}</h3></div>{body}</div>')
    return (f'<div class="org" aria-label="QEC Academy organisation chart"><div class="org-top" data-reveal>'
            f'<div class="org-dh"><svg viewBox="0 0 24 24" aria-hidden="true">{DEPT_ICON["leadership"]}</svg><h3>{e(depts["leadership"])}</h3></div>'
            f'<div class="org-people">{lead_html}</div></div><div class="org-line" aria-hidden="true"></div>'
            f'<div class="org-row">{"".join(cols)}</div></div>')


def filter_bar(fac):
    subs = sorted({s for p in fac for s in p["subjects"]}, key=lambda s: SUBJECT_ORDER.index(s) if s in SUBJECT_ORDER else 99)
    classes = sorted({c for p in fac for c in p["classes"]}, key=lambda c: CLASS_ORDER.index(c))
    btn = lambda f, v, label, on=False: f'<button class="fbtn" type="button" data-tf="{f}" data-v="{e(v)}" aria-pressed="{"true" if on else "false"}">{e(label)}</button>'
    return ('<div class="tfilter" data-reveal>'
            '<label class="tsearch"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
            '<span class="sr">Search teachers by name</span><input type="search" id="t-q" placeholder="Search by Name" autocomplete="off"></label>'
            '<div class="frow" role="group" aria-label="Subject">' + btn("subject", "any", "All Subjects", True) +
            "".join(btn("subject", s, subj(s)) for s in subs) + '</div>'
            '<div class="frow" role="group" aria-label="Class and version">' + btn("class", "any", "All Classes", True) +
            "".join(btn("class", c, c) for c in classes) + '<span class="fsep" aria-hidden="true"></span>' +
            btn("version", "any", "Both Versions", True) + btn("version", "BV", "Bangla Version") + btn("version", "EV", "English Version") +
            '</div><p class="tcount" aria-live="polite"><b id="t-n">' + str(len(fac)) + '</b> teachers shown</p></div>')


def teachers_page(data):
    fac = faculty(data)
    nsub = len({s for p in fac for s in p["subjects"]})
    nbatch = len({(b["class"], b["shift"], b["version"]) for p in fac for b in p["batches"]})
    ft = sum(1 for p in fac if p.get("employment") == "Full-Time")
    meta = '<!--meta title="Our Teachers" desc="Meet the QEC Academy faculty: Bangla, English, Mathematics, Science, Social Science and ICT teachers for Class 4, 5 and 6, Bangla and English version." nav="teachers" -->'
    body = f"""
<section class="page-hero t-hero">
  <span class="aurora a1" aria-hidden="true"></span><span class="aurora a2" aria-hidden="true"></span>
  <div class="wrap">
    <p class="crumbs"><a href="index.html">Home</a> / Our Teachers</p>
    <h1>The Teachers Behind Every Class</h1>
    <p class="bn-sub" lang="bn">যাঁদের হাতে গড়ে ওঠে ভিত্তি</p>
    <p class="lead">Every QEC batch is taught by subject specialists who know the Cadet College Admission pattern. Find your child's teacher by subject, class or version.</p>
    <div class="t-stats">
      <div><b data-count="{len(fac)}">{len(fac)}</b><span>Teachers</span></div>
      <div><b data-count="{ft}">{ft}</b><span>Full-Time</span></div>
      <div><b data-count="{nsub}">{nsub}</b><span>Subjects</span></div>
      <div><b data-count="{nbatch}">{nbatch}</b><span>Live Batches Covered</span></div>
    </div>
  </div>
  <div class="t-orbit" aria-hidden="true">{"".join(avatar(p, "tav orb") for p in fac[:8])}</div>
</section>
<section class="section">
  <div class="wrap">
    {filter_bar(fac)}
    <div class="tgrid" id="tgrid" data-stagger>{"".join(card(p, "h2") for p in fac)}</div>
    <div class="tempty" id="t-empty" hidden><p>No teacher matches these filters.</p><button class="btn btn-ghost btn-sm" type="button" id="t-clear">Clear Filters</button></div>
  </div>
</section>
<section class="section section-tint" id="team">
  <div class="wrap">
    <div class="sec-head" data-reveal><span class="kicker">How QEC Is Organised</span><h2>Our Team</h2><p>Teachers, exams, admissions and technology working as one academy.</p></div>
    {organogram(data)}
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="cta-band" data-reveal="zoom">
      <span class="aurora a2" aria-hidden="true" style="opacity:.35"></span>
      <div><h2>Sit a Class With Our Teachers</h2><p>Book a free live class and see how QEC teaches before you decide.</p></div>
      <div class="gap-row"><a class="btn btn-amber" href="free-class.html">Book a Free Class</a><a class="btn btn-glass" href="courses.html">See Courses</a></div>
    </div>
  </div>
</section>"""
    return meta + body


def profile_page(p, data):
    fac = faculty(data)
    fn = first_name(p["name"])
    subs = [subj(s) for s in p["subjects"]]
    desc = f'{p["name"]} teaches {", ".join(subs)} at QEC Academy' + (f' ({class_span(p)}, {" and ".join(VERSION[v] for v in p["versions"])}).' if p["classes"] else ".")
    meta = f'<!--meta title="{p["name"].replace('"', "")}" desc="{desc.replace('"', "")}" nav="teachers" -->'
    rows = "".join(
        f'<tr><th scope="row">{e(b["class"])}<small>{e(CLASS_TRACK.get(b["class"], ""))}</small></th>'
        f'<td>{e(b["shift"])}</td><td><span class="vtag v-{b["version"].lower()}">{e(b["version"])}</span> {e(VERSION[b["version"]])}</td>'
        f'<td>{subj_chips(b["subjects"])}</td></tr>'
        for b in p["batches"])
    timeline = "".join(
        f'<li class="{"on" if c in p["classes"] else ""}"><b>{e(c)}</b><span>{e(CLASS_TRACK[c])}</span></li>' for c in CLASS_ORDER)
    peers = [q for q in fac if q["slug"] != p["slug"] and set(q["subjects"]) & set(p["subjects"])]
    peers.sort(key=lambda q: (-len(set(q["subjects"]) & set(p["subjects"])), q["name"]))
    peers_html = "".join(card(q) for q in peers[:4])
    first_class = p["classes"][-1] if p["classes"] else ""
    apply_href = "free-class.html" + (f"?class={first_class.replace(' ', '%20')}" if first_class else "")
    title_chip = f'<span class="chip chip-amber">{e(p["title"])}</span>' if p.get("title") else ""
    emp_chip = f'<span class="chip">{e(p.get("employment", ""))} Faculty</span>' if p.get("employment") else ""
    subject_tiles = "".join(
        f'<div class="stile k-{SUBJECT_KEY.get(s, "ma")}"><svg viewBox="0 0 24 24" aria-hidden="true">{ICON.get(SUBJECT_KEY.get(s, "ma"))}</svg>'
        f'<b>{e(subj(s))}</b><span>{sum(1 for b in p["batches"] if s in b["subjects"])} batch{"es" if sum(1 for b in p["batches"] if s in b["subjects"]) != 1 else ""}</span></div>'
        for s in p["subjects"])
    ld = json.dumps({"@context": "https://schema.org", "@type": "Person", "name": p["name"],
                     "jobTitle": p.get("title") or headline(p), "knowsAbout": subs,
                     "worksFor": {"@type": "EducationalOrganization", "name": "QEC Academy", "url": "https://qecacademy.com/"},
                     "url": f"https://qecacademy.com/teacher-{p['slug']}.html"}, ensure_ascii=False)
    body = f"""
<script type="application/ld+json">{ld}</script>
<section class="page-hero p-hero k-{p['key']}">
  <span class="aurora a1" aria-hidden="true"></span><span class="aurora a2" aria-hidden="true"></span>
  <div class="wrap p-hero-in">
    <div class="p-photo" data-reveal="zoom">{avatar(p, "tav xl")}<span class="p-ring" aria-hidden="true"></span></div>
    <div>
      <p class="crumbs"><a href="index.html">Home</a> / <a href="teachers.html">Our Teachers</a> / {e(p['name'])}</p>
      <h1>{e(p['name'])}</h1>
      <p class="p-role">{e(headline(p))}</p>
      <div class="chips p-chips">{title_chip}{emp_chip}{chips([class_span(p)] if p['classes'] else [])}{chips(VERSION[v] for v in p['versions'])}</div>
      <div class="gap-row"><a class="btn btn-amber" href="{apply_href}">Book a Free Class <span class="ar" aria-hidden="true">›</span></a><a class="btn btn-glass" href="teachers.html">All Teachers</a></div>
    </div>
  </div>
</section>
<section class="section">
  <div class="wrap p-grid">
    <div>
      <div class="sec-head" data-reveal><span class="kicker">Subjects</span><h2>What {e(fn)} Teaches</h2></div>
      <div class="stiles" data-stagger>{subject_tiles}</div>
      <div class="sec-head p-sub" data-reveal><span class="kicker">2026 Session</span><h2>Batches</h2><p>The live batches {e(fn)} teaches in the 2026 session.</p></div>
      <div class="tbl-wrap" data-reveal><table class="tbl p-tbl"><thead><tr><th scope="col">Class</th><th scope="col">Shift</th><th scope="col">Version</th><th scope="col">Subjects</th></tr></thead><tbody>{rows or '<tr><td colspan="4">Batch list will be published with the 2027 routine.</td></tr>'}</tbody></table></div>
    </div>
    <aside class="p-side">
      <div class="panel" data-reveal>
        <h3>On the QEC Path</h3>
        <ol class="p-path">{timeline}</ol>
        <p class="muted mb-0">Highlighted classes are the ones {e(fn)} teaches.</p>
      </div>
      <div class="panel p-cta" data-reveal>
        <h3>Learn With {e(fn)}</h3>
        <p>Sit one live class free of charge. Our admission team will match your child to the right batch.</p>
        <a class="btn btn-plum btn-block" href="{apply_href}">Book a Free Class</a>
        <a class="btn btn-ghost btn-block" href="https://wa.me/8801841233235" rel="noopener" target="_blank">Ask on WhatsApp</a>
        <p class="p-mail"{'' if p['own_mail'] else ' data-teacher="' + e(p['name']) + '"'}>Write to {e(fn)}<br>{mail_link(p['addr'], who='' if p['own_mail'] else p['name'])}</p>
      </div>
    </aside>
  </div>
</section>
{f'''<section class="section section-tint">
  <div class="wrap">
    <div class="sec-head-row" data-reveal><div class="sec-head"><span class="kicker">Same Subjects</span><h2>Teaching Colleagues</h2></div><a class="btn btn-ghost" href="teachers.html">All Teachers</a></div>
    <div class="tgrid" data-stagger>{peers_html}</div>
  </div>
</section>''' if peers_html else ''}"""
    return meta + body


def home_band(data):
    fac = faculty(data)
    cards = "".join(card(p) for p in fac)
    return f"""<section class="section t-band" aria-labelledby="t-band-h">
  <div class="wrap">
    <div class="sec-head-row" data-reveal>
      <div class="sec-head"><span class="kicker">Our Faculty</span><h2 id="t-band-h">Meet Your Teachers</h2><p>{len(fac)} subject teachers across Bangla, English, Mathematics, Science, Social Science and ICT.</p></div>
      <a class="btn btn-plum" href="teachers.html">Meet All Teachers</a>
    </div>
  </div>
  <div class="t-rail" data-rail><div class="t-rail-track">{cards}</div></div>
  <div class="wrap t-rail-ctl"><button class="rail-btn" type="button" data-rail-prev aria-label="Previous teachers">‹</button><button class="rail-btn" type="button" data-rail-next aria-label="Next teachers">›</button></div>
</section>"""


def about_block(data):
    fac = faculty(data)
    return (f'<div class="sec-head" data-reveal><span class="kicker">Our Faculty</span><h2>Our Teacher Panel</h2>'
            f'<p>{len(fac)} teachers, each a specialist in their subjects. Open a profile to see the classes and batches they teach.</p></div>'
            f'<div class="tgrid" data-stagger>{"".join(card(p) for p in fac)}</div>'
            f'<div class="sec-head p-sub" data-reveal id="team"><span class="kicker">How QEC Is Organised</span><h2>Our Team</h2></div>{organogram(data)}')


def expand(body, data):
    fac = faculty(data)
    body = body.replace("<!--#team:home-->", home_band(data)).replace("<!--#team:about-->", about_block(data))
    body = body.replace("{{team.faculty}}", str(len(fac)))
    body = body.replace("{{team.subjects}}", str(len({s for p in fac for s in p["subjects"]})))
    return body


def pages(data):
    """[(filename, source text)] of generated www pages."""
    out = [("teachers.html", teachers_page(data))]
    out += [(f"teacher-{p['slug']}.html", profile_page(p, data)) for p in faculty(data)]
    return out
