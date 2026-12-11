#!/usr/bin/env python3
"""Build the production copy of the site for worldcloud.com into ./prod.
Strips noindex from real pages, rewrites hosts to the production domain, regenerates sitemap and robots."""
import glob, os, re, shutil, subprocess, sys
HOST = os.environ.get("SITE_HOST", "https://worldcloud.com")
OUT = "prod"
SKIP = {".git", ".github", "scripts", OUT, "CNAME", ".nojekyll", "claude-code-not-responding-filemaker-adk.html"}
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
for name in os.listdir("."):
    if name in SKIP or name.startswith("."): continue
    (shutil.copytree if os.path.isdir(name) else shutil.copy2)(name, os.path.join(OUT, name))
def lastmod(path):
    r = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], capture_output=True, text=True)
    return r.stdout.strip() or None
LASTMOD = {f: lastmod(f) for f in glob.glob("**/*.html", recursive=True) if not f.startswith(OUT + "/")}
os.chdir(OUT)
pages = []
for f in glob.glob("**/*.html", recursive=True):
    s = open(f).read()
    s = s.replace("https://adk.worldcloud.com", HOST)
    stub = 'http-equiv="refresh"' in s
    keep = "keep-noindex" in s
    if not stub and not keep:
        s = re.sub(r'<meta name="robots" content="noindex, follow">\n?', "", s)
        pages.append(f)
    open(f, "w").write(s)
out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for f in sorted(pages):
    p = f[:-10] if f.endswith("index.html") else f
    lm = LASTMOD.get(f)
    out.append(f"  <url><loc>{HOST}/{p}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + "</url>")
out.append("</urlset>")
open("sitemap.xml", "w").write("\n".join(out) + "\n")
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {HOST}/sitemap.xml\n")
print(f"built {len(pages)} pages into {OUT}/")
