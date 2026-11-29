#!/usr/bin/env python3
"""Read-only SEO metadata audit for the published homepage."""
from pathlib import Path
from html.parser import HTMLParser
import json

class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head=False; self.in_title=False; self.title=""; self.meta=[]; self.links=[]; self.jsonld=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="head": self.in_head=True
        if not self.in_head: return
        if tag=="title": self.in_title=True
        if tag=="meta": self.meta.append(a)
        if tag=="link": self.links.append(a)
        if tag=="script" and a.get("type")=="application/ld+json": self.jsonld+=1
    def handle_endtag(self, tag):
        if tag=="title": self.in_title=False
        if tag=="head": self.in_head=False
    def handle_data(self, data):
        if self.in_title: self.title+=data

p=HeadParser()
with Path("index.html").open(encoding="utf-8") as f:
    # Metadata is expected in the document head, before large inline image data.
    p.feed(f.read(150000))
def meta(name):
    return next((x.get("content","") for x in p.meta if x.get("name")==name or x.get("property")==name),"")
def link(rel):
    return next((x.get("href","") for x in p.links if rel in x.get("rel","").split()),"")
report={"title":p.title.strip(),"description":meta("description"),"robots":meta("robots"),
"canonical":link("canonical"),"og:title":meta("og:title"),"og:description":meta("og:description"),
"og:image":meta("og:image"),"twitter:card":meta("twitter:card"),
"favicon":link("icon"),"structured_data_blocks":p.jsonld}
print(json.dumps(report,indent=2))

# Audit every canonical sitemap target without modifying public files.
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from collections import defaultdict
import re
root=Path(".")
urls=[e.text or "" for e in ET.parse("sitemap.xml").findall(".//{*}loc")]
issues=[]
pages=[]
titles=defaultdict(list)
descriptions=defaultdict(list)
if len(urls)!=len(set(urls)): issues.append("Duplicate sitemap URLs")
if "Sitemap: https://jus3d.com/sitemap.xml" not in Path("robots.txt").read_text(): issues.append("Missing sitemap declaration in robots.txt")
for url in dict.fromkeys(urls):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!="jus3d.com" or u.query or u.fragment or ".." in u.path.split("/"):
        issues.append("Invalid sitemap URL: "+url)
        continue
    path=root/(u.path.lstrip("/") + ("index.html" if u.path.endswith("/") else ""))
    if not path.is_file():
        issues.append("Missing page: "+url)
        continue
    html=path.read_text(encoding="utf-8")
    head=re.search(r"<head\b[^>]*>.*?</head\s*>",html,re.I|re.S)
    if not head:
        issues.append("Missing head: "+url)
        continue
    parser=HeadParser()
    parser.feed(head.group())
    title=parser.title.strip()
    desc=[m.get("content","").strip() for m in parser.meta if m.get("name","").lower()=="description"]
    canon=[l.get("href","") for l in parser.links if "canonical" in l.get("rel","").lower().split()]
    robots=[m.get("content","").lower() for m in parser.meta if m.get("name","").lower() in ("robots","googlebot")]
    if not title: issues.append("Missing title: "+url)
    if len(desc)!=1 or not desc[0]: issues.append("Missing or duplicate description: "+url)
    if canon!=[url]: issues.append("Canonical mismatch: "+url+" "+str(canon))
    if any("noindex" in v or re.search(r"\bnone\b",v) for v in robots): issues.append("Indexing blocked: "+url)
    blocks=re.findall(r"""<script\b[^>]*type\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script\s*>""",head.group(),re.I|re.S)
    if len(blocks)!=parser.jsonld:
        issues.append("JSON-LD extraction mismatch: "+url)
    for block in blocks:
        try: json.loads(block)
        except ValueError: issues.append("Invalid JSON-LD: "+url)
    if title: titles[title].append(url)
    if desc and desc[0]: descriptions[desc[0]].append(url)
    pages.append({"url":url,"title":title,"description":desc,"canonical":canon,"structured_data_blocks":parser.jsonld})
for label,values in (("title",titles),("description",descriptions)):
    for value,locations in values.items():
        if len(locations)>1: issues.append("Duplicate "+label+": "+", ".join(locations))
audit={"sitemap_urls":len(urls),"pages_audited":len(pages),"issues":issues,"pages":pages}
print(json.dumps(audit,indent=2))
Path("seo-sitewide-report.json").write_text(json.dumps(audit,indent=2))

if not urls or len(pages)!=len(set(urls)):
    raise SystemExit("Incomplete sitemap audit: inspect report before merging")
