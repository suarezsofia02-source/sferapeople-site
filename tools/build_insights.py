#!/usr/bin/env python3
"""Builds /insights (index) and insights/<slug>.html from tools/insights/*.md.
Each .md has a front matter block (title, slug, description, date, read) and a small
markdown body (## headings, paragraphs, - and 1. lists, tables, **bold**, [links](url)).
Run from the repo root:  python3 tools/build_insights.py   then   python3 tools/build_roles.py
(build_roles.py refreshes sitemap.xml and includes the insights pages)."""
import datetime, re, json, html, os, glob
BASE = "https://sferapeople.com"
src = open("searches.html").read()
head = src[:src.index("</head>")]
body_open = src[src.index("</head>"):src.index('  <section style="position: relative; padding: 48px 24px 112px')]
foot = src[src.index("  <footer"):src.index("</footer>") + len("</footer>")]

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: '<a href="%s"%s>%s</a>' % (
        m.group(2), ' target="_blank" rel="noopener"' if m.group(2).startswith("http") else "", m.group(1)), t)
    return t

def render(md):
    out, lines, i = [], md.strip().split("\n"), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln: i += 1; continue
        if ln.startswith("### "):
            out.append("<h3>%s</h3>" % inline(ln[4:])); i += 1
        elif ln.startswith("## "):
            out.append("<h2>%s</h2>" % inline(ln[3:])); i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            hdr, body = rows[0], [r for r in rows[2:]]
            out.append('<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join("<th>%s</th>" % inline(c) for c in hdr),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in body)))
        elif ln.startswith("- ") or re.match(r"\d+\. ", ln):
            tag = "ul" if ln.startswith("- ") else "ol"
            items = []
            while i < len(lines) and (lines[i].startswith("- ") or re.match(r"\d+\. ", lines[i])):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i].rstrip())); i += 1
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(x) for x in items), tag))
        else:
            para = [ln]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"(### |## |\||- |\d+\. )", lines[i]):
                para.append(lines[i].rstrip()); i += 1
            out.append("<p>%s</p>" % inline(" ".join(para)))
    return "\n".join(out)

def parse(path):
    raw = open(path).read()
    _, fm, body = raw.split("---\n", 2)
    meta = dict(l.split(": ", 1) for l in fm.strip().split("\n"))
    return meta, body

def set_head(h, title, desc, url, og_type):
    h = h.replace("Open roles | sfera", html.escape(title, quote=True))
    a = h.index('<meta name="description" content="') + len('<meta name="description" content="')
    h = h[:a] + html.escape(desc, quote=True) + h[h.index('"', a):]
    h = h.replace('<meta property="og:description" content="Roles we are hiring for right now.">',
                  '<meta property="og:description" content="%s">' % html.escape(desc, quote=True))
    h = h.replace('content="website"', 'content="%s"' % og_type)
    h = h.replace("https://sferapeople.com/searches", url)
    if 'rel="canonical"' in h: return h
    return h.replace('<link rel="icon"', '<link rel="canonical" href="%s">\n<link rel="icon"' % url, 1)

STYLE = '''<style>
.art{max-width:720px;margin:0 auto;display:flex;flex-direction:column;gap:18px}
.art h1{margin:0;font-size:clamp(32px,4.4vw,48px);line-height:1.08;font-weight:500;letter-spacing:-.04em}
.art h2{margin:26px 0 0;font-size:22px;line-height:30px;font-weight:600;letter-spacing:-.02em}
.art h3{margin:14px 0 0;font-size:18px;line-height:26px;font-weight:600;letter-spacing:-.01em}
.art p,.art li{font-size:17px;line-height:28px;color:#3a3560;margin:0}
.art ul,.art ol{margin:0;padding-left:22px;display:flex;flex-direction:column;gap:8px}
.art strong{color:#14112b}
.kick{margin:0;font:500 12px/16px 'Geist Mono',monospace;letter-spacing:.1em;text-transform:uppercase;color:#565075}
.kick a{color:#4a3cc9;text-decoration:none}
.tw{overflow-x:auto;border:1px solid #d8d3f0;border-radius:16px;background:rgba(255,255,255,.65)}
.tw table{width:100%;border-collapse:collapse;font-size:16px}
.tw th,.tw td{text-align:left;padding:12px 18px;border-bottom:1px solid #d8d3f0}
.tw th{font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#565075}
.tw tr:last-child td{border-bottom:0}
.tw td:last-child{font-weight:600;color:#4a3cc9;white-space:nowrap}
.cta{display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between;margin-top:18px;padding:26px 28px;border-radius:24px;background:#0d0b24;color:#fff}
.cta h2{margin:0;font-size:22px;color:#fff}
.cta p{margin:6px 0 0;color:#cfcaf5;font-size:16px;line-height:24px}
.btn{display:inline-block;padding:13px 24px;border-radius:9999px;background:#fff;color:#14112b !important;text-decoration:none;font-size:15px;white-space:nowrap}
.ic{display:flex;flex-direction:column;gap:8px;padding:24px 26px;border-radius:20px;background:rgba(255,255,255,.65);border:1px solid #d8d3f0;text-decoration:none;color:#14112b !important}
.ic:hover{border-color:#8f86e8;background:#fff}
.ic h2{margin:0;font-size:22px;line-height:28px;font-weight:600;letter-spacing:-.02em}
.ic p{margin:0;font-size:16px;line-height:25px;color:#565075}
.ic .tg{display:flex;align-items:center;gap:12px}.ic .tg b{font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#4a3cc9;background:#e9e5fb;border-radius:999px;padding:5px 11px}.ic .tg span{color:#8a84a8}
.by{margin:-6px 0 0;font-size:15px;color:#565075}
.method{margin:8px 0 0;padding:16px 20px;border-radius:16px;background:rgba(255,255,255,.65);border:1px solid #d8d3f0;font-size:15px !important;line-height:24px !important}
.pub{margin-top:40px;font-size:14px;color:#8a84a8}
.ic span{font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#4a3cc9}
</style>
'''
def cta():
    return '<div class="cta"><div><h2>Growing your team?</h2><p>Whether it is your first hire or your fiftieth, tell us what you need and we will tell you how we can help.</p></div><a class="btn" href="https://cal.com/sofia-suarez-ms4fk6/intro" target="_blank" rel="noopener">Book a call</a></div>'

CAND_CTA = {"what-to-expect-from-a-hiring-process-at-a-us-company", "interviewing-in-english-when-it-is-your-second-language", "linkedin-profile-recruiters-actually-find"}
def cta_candidate():
    return '<div class="cta"><div><h2>Looking for your next role?</h2><p>Tell us what you are aiming for and we will tell you honestly if and how we can help.</p></div><a class="btn" href="https://cal.com/sofia-suarez-ms4fk6/sfera-candidates" target="_blank" rel="noopener">Book a call</a></div>'
os.makedirs("insights", exist_ok=True)
MANUAL = {"career-coaching-session-tell-your-story-in-interviews": {
    "slug": "career-coaching-session-tell-your-story-in-interviews", "tag": "Careers", "read": "5 min read",
    "title": "Career coaching session: how to tell your story in interviews",
    "description": "Strong background, but your story isn't landing in interviews? How a 1:1 career coaching session with sfera works, who it helps and what it can't promise."}}
for f in glob.glob("insights/*.html"):
    if os.path.basename(f)[:-5] not in MANUAL: os.remove(f)
arts = []
ORDER = ["how-to-hire-senior-engineers-in-latam", "hiring-software-engineers-in-argentina", "contractor-vs-employee-eor-latam-engineers", "latam-senior-engineer-salary-poll", "what-i-learned-scaling-hiring-from-40-to-100", "hiring-process-before-your-first-hires", "ai-in-hr-what-to-automate-and-what-a-person-decides", "what-latam-engineers-want-from-us-jobs"]
for p in sorted(glob.glob("tools/insights/*.md"), key=lambda x: ORDER.index(os.path.basename(x)[:-3]) if os.path.basename(x)[:-3] in ORDER else 99):
    m, body = parse(p); arts.append(m)
    url = "%s/insights/%s" % (BASE, m["slug"])
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": m["title"],
          "description": m["description"], "datePublished": m["date"], "dateModified": m["date"],
          "mainEntityOfPage": url, "author": {"@type": "Person", "name": "Sofía Suárez", "jobTitle": "Founder of sfera", "url": BASE},
          "publisher": {"@type": "Organization", "name": "sfera", "url": BASE}}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "sfera", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Insights", "item": BASE + "/insights"},
        {"@type": "ListItem", "position": 3, "name": m["title"], "item": url}]}
    method = ('<p class="method"><strong>Method:</strong> %s</p>' % inline(m["method"])) if m.get("method") else ""
    page = (set_head(head, m["title"] + " | sfera", m["description"], url, "article")
            + '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
            + '<script type="application/ld+json">%s</script>\n' % json.dumps(bc, ensure_ascii=False)
            + STYLE + body_open
            + '''  <section style="position: relative; padding: 48px 24px 112px; background: #f3f1fb;">
    <article class="art">
      <p class="kick"><a href="/insights">Insights</a> / %s / %s</p>
      <h1>%s</h1>
      <p class="by">By Sofía Suárez, founder of sfera</p>
%s
      %s
      <p class="pub">Published %s</p>
      %s
    </article>
  </section>

''' % (html.escape(m["tag"]), html.escape(m["read"]), html.escape(m["title"]), render(body), method, datetime.date.fromisoformat(m["date"]).strftime("%B %-d, %Y"), cta_candidate() if m["slug"] in CAND_CTA else cta())
            + foot + "\n</div>\n</body>\n</html>\n")
    open("insights/%s.html" % m["slug"], "w").write(page)

url = BASE + "/insights"
FOR_CANDIDATES = ["career-coaching-session-tell-your-story-in-interviews", "what-to-expect-from-a-hiring-process-at-a-us-company", "interviewing-in-english-when-it-is-your-second-language", "linkedin-profile-recruiters-actually-find", "what-latam-engineers-want-from-us-jobs"]
THUMB = {"how-to-hire-senior-engineers-in-latam": ("#4a3cc9,#8f86e8", "1"), "hiring-software-engineers-in-argentina": ("#6a5ae0,#f2a7c3", "AR"),
 "contractor-vs-employee-eor-latam-engineers": ("#0d0b24,#4a3cc9", "203"), "latam-senior-engineer-salary-poll": ("#0d0b24,#8f86e8", "524"),
 "what-i-learned-scaling-hiring-from-40-to-100": ("#8f86e8,#f2a7c3", "100"), "hiring-process-before-your-first-hires": ("#4a3cc9,#f2a7c3", "10"),
 "ai-in-hr-what-to-automate-and-what-a-person-decides": ("#14112b,#6a5ae0", "AI"), "career-coaching-session-tell-your-story-in-interviews": ("#f2a7c3,#8f86e8", "1:1"),
 "what-latam-engineers-want-from-us-jobs": ("#8f86e8,#4a3cc9", "4"),
 "what-to-expect-from-a-hiring-process-at-a-us-company": ("#6a5ae0,#f2a7c3", "US"), "interviewing-in-english-when-it-is-your-second-language": ("#4a3cc9,#f2a7c3", "EN"),
 "linkedin-profile-recruiters-actually-find": ("#8f86e8,#f2a7c3", "in")}
allm = arts + [m for m in MANUAL.values()]
def row(m):
    g, n = THUMB.get(m["slug"], ("#4a3cc9,#8f86e8", ""))
    return ('<a class="ir" href="/insights/%s"><div class="th" style="background:linear-gradient(135deg,%s)"><i>%s</i><b>%s</b></div>'
            '<div><h2 class="t">%s</h2><p class="mt">%s &middot; %s</p><p class="d">%s</p></div></a>') % (
        m["slug"], g, html.escape(n), html.escape(m["tag"]), html.escape(m["title"]), html.escape(m["tag"]), html.escape(m["read"]), html.escape(m["description"]))
def block(bid, h, sub, items):
    return '<div class="blk" id="%s"><div class="bh"><h2>%s</h2><p>%s</p></div>%s</div>' % (bid, h, sub, "".join(row(m) for m in items))
fnd = [m for m in arts if m["slug"] not in FOR_CANDIDATES]
cnd = [m for m in allm if m["slug"] in FOR_CANDIDATES]
cnd.sort(key=lambda m: FOR_CANDIDATES.index(m["slug"]))
cards = (block("founders", 'For <em>founders</em>', "Hiring strategy, pay data and process for teams building in Latin America.", fnd)
         + block("candidates", 'For <em>candidates</em>', "Interviews, offers and what to expect from a remote job at a US company.", cnd))
IX = '''<style>
.jump{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 0}
.jump a{display:inline-flex;align-items:center;gap:10px;padding:12px 20px;border-radius:99px;border:1px solid #d8d3f0;background:rgba(255,255,255,.65);color:#14112b;text-decoration:none;font-weight:500;font-size:15px}
.jump a:hover{border-color:#4a3cc9}.jump a span{transition:transform .25s}.jump a:hover span{transform:translateY(3px)}
.blk{margin-top:56px;scroll-margin-top:90px}
.bh{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:1px solid #d8d3f0;padding-bottom:14px}
.bh h2{margin:0;font-family:'Instrument Serif',Georgia,serif;font-weight:400;font-size:clamp(38px,6vw,56px);line-height:1;letter-spacing:-.02em}
.bh h2 em{font-style:italic;color:#4a3cc9}
.bh p{margin:0;max-width:380px;font-size:15px;line-height:24px;color:#565075}
.ir{display:grid;grid-template-columns:168px 1fr;gap:24px;align-items:center;padding:24px 0;border-bottom:1px solid #d8d3f0;text-decoration:none;color:#14112b}
.ir:hover .t{color:#4a3cc9}.ir:hover .th{transform:rotate(-2deg) scale(1.03)}
.th{height:112px;border-radius:16px;position:relative;overflow:hidden;transition:transform .3s;display:flex;align-items:flex-end;padding:12px;color:#fff}
.th b{position:relative;font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase}
.th i{position:absolute;right:10px;top:-6px;font:normal 60px/1 'Instrument Serif',Georgia,serif;opacity:.28}
.ir .t{margin:0 0 6px;font-size:clamp(20px,2.6vw,26px);line-height:1.2;font-weight:500;letter-spacing:-.02em;transition:color .2s;text-wrap:balance}
.ir .mt{margin:0 0 8px;font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#4a3cc9}
.ir .d{margin:0;font-size:15.5px;line-height:24px;color:#565075;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
@media(max-width:640px){.ir{grid-template-columns:1fr;gap:14px}.th{height:96px}}
@media(prefers-reduced-motion:reduce){.th,.jump a span{transition:none}}
</style>'''
idx = (set_head(head, "People Strategy Hub: HR Data, Polls and Guides | sfera", "Hiring intelligence for local and global companies: market signals on pay, contract setups and hiring processes. Practical guides and articles for companies building world class teams.", url, "website")
       + STYLE + IX + body_open + '''  <section style="position: relative; padding: 48px 24px 112px; background: #f3f1fb;">
    <div class="art" style="max-width:1000px">
      <p class="kick">Insights</p>
      <h1 style="font-size:clamp(40px,5vw,60px);line-height:1">People <em style="font-family:'Instrument Serif',Georgia,serif;font-weight:400;color:#4a3cc9;">strategy</em> hub</h1>
      <p style="max-width:620px;font-size:18px;line-height:28px;color:#565075">Hiring intelligence for local and global companies: market signals on pay, contract setups and the trade-offs in every hiring process, from the people on the other side of the offer. Practical guides and articles for companies building world class teams.</p>
      <div class="jump"><a href="#founders">For founders <span>&darr;</span></a><a href="#candidates">For candidates <span>&darr;</span></a></div>
      %s
      %s
    </div>
  </section>

''' % (cards, cta()) + foot + "\n</div>\n</body>\n</html>\n")
open("insights.html", "w").write(idx)
print("built", len(arts), "articles + index")
