#!/usr/bin/env python3
"""Builds one static page per open search (roles/<slug>.html) from searches.json,
with JobPosting structured data for Google for Jobs, and refreshes sitemap.xml.
Run from the repo root after editing searches.json:  python3 tools/build_roles.py
Evergreen (always open) entries get a page but no JobPosting markup."""
import json, html, os, glob, subprocess, datetime
BASE = "https://sferapeople.com"
LOC = {  # slug -> (locality, region, country, employmentType or None)
    "software-engineer-ai": ("Buenos Aires", "Buenos Aires", "AR", "FULL_TIME"),
    "software-engineer-infrastructure": ("Buenos Aires", "Buenos Aires", "AR", "FULL_TIME"),
    "software-engineer-backend-nodejs": ("Buenos Aires", "Buenos Aires", "AR", None),
}
LISTS = {"What you will do", "What we are looking for"}

TODAY = datetime.date.today().isoformat()
def lastmod(path):
    """Commit date of the file, or today if it has uncommitted changes (e.g. just regenerated)."""
    try:
        if subprocess.run(["git", "status", "--porcelain", "--", path], capture_output=True, text=True).stdout.strip():
            return TODAY
        d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], capture_output=True, text=True).stdout.strip()
        return d or TODAY
    except Exception:
        return TODAY

# static fallback list of open searches inside searches.html (the page script redraws it)
def _static_cards():
    out = []
    for s in json.load(open("searches.json"))["searches"]:
        tags = [s["industry"], s["country"] + " \u00b7 " + s["modality"], s["seniority"]] + (["Always open"] if s.get("evergreen") else [])
        out.append('<article class="card"><div><h3><a href="/roles/%s" style="color:inherit;text-decoration:none">%s</a></h3><p>%s</p><div class="tags">%s</div></div><a class="btn" href="/talent?role=%s">Apply</a></article>' % (
            s["slug"], html.escape(s["title"]), html.escape(s["summary"]), "".join("<span>%s</span>" % html.escape(t) for t in tags), s["slug"]))
    return "\n".join(out)
_s = open("searches.html").read()
_a, _b = "<!--static-list-->", "<!--/static-list-->"
if _a in _s:
    _s = _s[:_s.index(_a) + len(_a)] + "\n" + _static_cards() + "\n" + _s[_s.index(_b):]
    open("searches.html", "w").write(_s)
src = open("searches.html").read()
head = src[:src.index("</head>")]
body_open = src[src.index("</head>"):src.index('  <section style="position: relative; padding: 48px 24px 112px')]
foot = src[src.index("  <footer"):src.index("</footer>") + len("</footer>")]
data = json.load(open("searches.json"))["searches"]

def blocks(details):
    out, cur, items = [], None, []
    def flush():
        nonlocal items
        if not items: return
        if cur in LISTS:
            out.append("<ul>" + "".join("<li>%s</li>" % html.escape(i) for i in items) + "</ul>")
        else:
            out.extend("<p>%s</p>" % html.escape(i) for i in items)
        items = []
    for ln in details.split("\n"):
        ln = ln.strip()
        if not ln: continue
        if ln.startswith("## "):
            flush(); cur = ln[3:]; out.append("<h2>%s</h2>" % html.escape(cur))
        else:
            items.append(ln)
    flush()
    return "".join(out)

for f in glob.glob("roles/*.html"): os.remove(f)
urls = []
for s in data:
    slug, title = s["slug"], s["title"]
    desc_html = blocks(s.get("details") or s["summary"])
    url = "%s/roles/%s" % (BASE, slug)
    h = head.replace("Open roles | sfera", "%s | sfera" % title)
    a = h.index('<meta name="description" content="') + len('<meta name="description" content="')
    h = h[:a] + html.escape(s["summary"], quote=True) + h[h.index('"', a):]
    h = h.replace("https://sferapeople.com/searches", url)
    ld = ""
    if not s.get("evergreen"):
        loc = LOC[slug]
        j = {"@context": "https://schema.org", "@type": "JobPosting", "title": title,
             "description": desc_html, "datePosted": s["posted"],
             "identifier": {"@type": "PropertyValue", "name": "sfera", "value": slug},
             "hiringOrganization": {"@type": "Organization", "name": "confidential"},
             "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress",
                 "addressLocality": loc[0], "addressRegion": loc[1], "addressCountry": loc[2]}},
             "industry": s["industry"], "url": url}
        if loc[3]: j["employmentType"] = loc[3]
        if s.get("valid_through"): j["validThrough"] = s["valid_through"] + "T23:59:00-03:00"
        ld = '<script type="application/ld+json">%s</script>\n' % json.dumps(j, ensure_ascii=False).replace("</", "<\\/")
    tags = [s["industry"], "%s · %s" % (s["country"], s["modality"]), s["seniority"]]
    page = h + ld + '''<style>
.role{max-width:760px;margin:0 auto;display:flex;flex-direction:column;gap:18px}
.role h2{margin:22px 0 0;font-size:20px;font-weight:600;letter-spacing:-.02em}
.role p,.role li{font-size:16px;line-height:26px;color:#565075;margin:0}
.role ul{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px}
.tags{display:flex;flex-wrap:wrap;gap:8px;font:500 11px/14px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#4a3cc9}
.tags span+span::before{content:"/";margin-right:8px;color:#b9b3ee}
.btn{display:inline-block;align-self:flex-start;padding:14px 26px;border-radius:9999px;background:#14112b;color:#fff !important;text-decoration:none;font-size:16px}
</style>
''' + body_open + '''  <section style="position: relative; padding: 48px 24px 112px; background: #f3f1fb;">
    <article class="role">
      <p style="font: 500 12px/16px 'Geist Mono', monospace; letter-spacing: .1em; text-transform: uppercase;"><a href="/searches">Open searches</a></p>
      <h1 style="margin: 0; font-size: clamp(34px, 4.4vw, 52px); line-height: 1.05; font-weight: 500; letter-spacing: -0.04em;">%s</h1>
      <div class="tags">%s</div>
      <p>%s</p>
      <a class="btn" href="/talent?role=%s">Apply for this role</a>
      %s
      <p style="font-size: 14px;">We run this search for one of our clients and share the company name once you are in process.</p>
      <a class="btn" href="/talent?role=%s">Apply for this role</a>
    </article>
  </section>

''' % (html.escape(title), "".join("<span>%s</span>" % html.escape(t) for t in tags),
       html.escape(s["summary"]), slug, desc_html, slug) + foot + "\n</div>\n</body>\n</html>\n"
    open("roles/%s.html" % slug, "w").write(page)
    urls.append(url)

fixed = {"/": "index.html", "/companies": "companies.html", "/for-talent": "for-talent.html", "/about": "about.html", "/security": "security.html", "/talent": "talent.html", "/searches": "searches.html", "/insights": "insights.html", "/privacy": "privacy.html"}
ins = sorted(os.path.basename(f)[:-5] for f in glob.glob("insights/*.html"))
def entry(loc, f): return "<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (loc, lastmod(f))
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
sm += [entry(BASE + p, f) for p, f in fixed.items()]
sm += [entry("%s/insights/%s" % (BASE, i), "insights/%s.html" % i) for i in ins]
sm += [entry(u, "roles/%s.html" % u.rsplit("/", 1)[1]) for u in urls]
open("sitemap.xml", "w").write("\n".join(sm + ["</urlset>"]) + "\n")
print("built", len(urls), "role pages")
