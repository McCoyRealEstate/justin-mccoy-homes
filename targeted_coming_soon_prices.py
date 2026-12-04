"""Optional, read-only public Coming Soon price enrichment after core validation."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

OLD_GUARD='D.h.forEach(h => { if (h.s === "S" || h.s === "C") h.np = 1; });'
NEW_GUARD='D.h.forEach(h => { if (h.s === "S" || h.s === "C") h.np = 1; if ((h.s === "S" || h.s === "C") && h.brochure_price_verified === h.p && Number.isInteger(h.p) && h.p >= 100000 && h.p <= 2000000) delete h.np; });'
SOON=("S","C")

def valid_price(p):
    return type(p) is int and 100000 <= p <= 2000000

def key(s):
    return " ".join(re.findall(r"[a-z0-9]+",str(s or "").casefold()))

def route(c):
    u=urlsplit(c.get("url") or "")
    parts=u.path.strip("/").split("/")
    if u.scheme!="https" or u.netloc.lower() not in ("www.lennar.com","lennar.com") or len(parts)!=5 or parts[:3]!=["new-homes","florida","orlando"] or parts[-1]!=c.get("id"):
        raise ValueError("Invalid official community route")
    return "https://www.lennar.com"+u.path.rstrip("/")+"/brochure"

def row_price(row):
    # Only a visible, exact Coming Soon row; no plan/collection price or range.
    if set(re.findall(r"BrochureHomesiteTable_(moveInReady|underConstruction|comingSoon|sold)__",row.get("html","")))!={"comingSoon"}:
        return None
    lines=[x.strip() for x in row.get("text","").splitlines() if x.strip()]
    if len(lines)!=5 or lines[0].upper()!=str(row.get("homesite","")).strip().upper():
        return None
    match=re.fullmatch(r"(?:Priced at\s+)?(\$\d{1,3}(?:,\d{3})+)(?:\s+(\$\d{1,3}(?:,\d{3})+))?",lines[1],re.I)
    if not match:
        return None
    p=int(match[1][1:].replace(",",""))
    if not valid_price(p):
        return None
    # Deliberately do not advertise a discount on Coming Soon homes.
    return {"homesite":lines[0].upper(),"price":p,"address":lines[4],"plan":lines[3]}

def enrich(data, fetch_rows):
    report={"targeted_communities":[],"verified":[],"masked":[],"errors":[],"authorizes_removal":False}
    communities={c["id"]:c for c in data["c"]}
    groups={}
    for h in data["h"]:
        if h.get("s") not in SOON:
            continue
        # Every refresh starts masked; no reuse of an earlier verified price.
        h["np"]=1
        h.pop("brochure_price_verified",None)
        groups.setdefault(h["cm"],[]).append(h)
    for cid,homes in groups.items():
        report["targeted_communities"].append(cid)
        try:
            url=route(communities[cid])
            raw=fetch_rows(url,communities[cid]["n"])
            counts=Counter(str(x.get("homesite","")).strip().upper() for x in raw)
            rows=[r for x in raw if (r:=row_price(x)) is not None and counts[r["homesite"]]==1]
            home_counts=Counter(str(h.get("lot",""))[-4:].upper() for h in homes)
            for h in homes:
                lot=str(h.get("lot",""))
                hs=lot[-4:].upper()
                address=key(h.get("a"))
                # TBD and generic placeholder addresses cannot prove identity.
                if not re.search(r"\d",address) or address.startswith("homesite") or len(lot)<5 or home_counts[hs]!=1:
                    continue
                matches=[x for x in rows if x["homesite"]==hs and key(x["address"])==address and key(x["plan"])==key(h.get("pl"))]
                if len(matches)!=1:
                    continue
                p=matches[0]["price"]
                h["p"]=h["w"]=p
                h["brochure_price_verified"]=p
                # Keep the stored mask for core reconciliation; only fresh evidence unlocks display.
                report["verified"].append({"lot":lot,"community":cid,"price":p,"source":url})
        except Exception as e:
            report["errors"].append({"community":cid,"error":str(e)[:240]})
    report["masked"]=[{"lot":h["lot"],"community":h["cm"]} for homes in groups.values() for h in homes if h.get("brochure_price_verified") != h.get("p") or not valid_price(h.get("p"))]
    return report

def browser_fetch(page,url,name):
    page.goto(url,wait_until="domcontentloaded",timeout=20000)
    if page.url.rstrip("/")!=url.rstrip("/"):
        raise ValueError("Brochure redirected away from exact route: "+urlsplit(page.url).netloc+urlsplit(page.url).path)
    if "performing security verification" in page.locator("body").inner_text(timeout=4000).casefold():
        raise ValueError("Provider access challenge")
    page.get_by_text(name,exact=True).first.wait_for(state="visible",timeout=8000)
    for selector in ("#onetrust-reject-all-handler","#onetrust-accept-btn-handler","#onetrust-close-btn-container button"):
        b=page.locator(selector).first
        if b.is_visible():
            b.click(timeout=3000)
            break
    tab=page.get_by_text("Availability",exact=True).first
    if tab.is_visible(): tab.click(timeout=4000)
    page.get_by_text("Available Homesites",exact=True).first.wait_for(state="visible",timeout=10000)
    for _ in range(30):
        controls=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
        visible=[x for x in controls.all() if x.is_visible()]
        if not visible: break
        before=page.locator("body").inner_text()
        visible[0].click(timeout=4000)
        page.wait_for_timeout(800)
        if page.locator("body").inner_text()==before: break
    return page.locator("body").evaluate("""body => Array.from(body.querySelectorAll('[class*="BrochureHomesiteTable_gridRow__"]')).filter(row=>row.getClientRects().length && row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]')).map(row=>({homesite:row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]').innerText.trim(),text:row.innerText,html:row.outerHTML}))""")

def update_candidate(html,fetch_rows):
    m=re.search(r"(?m)^const\s+D\s*=\s*",html)
    if not m: raise ValueError("Missing inventory constant")
    d,n=json.JSONDecoder().raw_decode(html[m.end():])
    before=json.loads(json.dumps(d))
    report=enrich(d,fetch_rows)
    # The optional pass may change only Coming Soon price fields, never inventory.
    assert d["c"]==before["c"] and len(d["h"])==len(before["h"])
    for a,b in zip(before["h"],d["h"]):
        allowed={"p","w","np","brochure_price_verified"} if a.get("s") in SOON else set()
        assert {k:v for k,v in a.items() if k not in allowed}=={k:v for k,v in b.items() if k not in allowed}
        if b.get("s") in SOON:
            assert b.get("np")==1
            assert "brochure_price_verified" not in b or (valid_price(b.get("p")) and b.get("brochure_price_verified")==b["p"]==b.get("w"))
    html=html[:m.end()]+json.dumps(d,separators=(",",":"),ensure_ascii=False)+html[m.end()+n:]
    if html.count(OLD_GUARD)==1 and NEW_GUARD not in html:
        html=html.replace(OLD_GUARD,NEW_GUARD,1)
    elif html.count(NEW_GUARD)!=1:
        raise ValueError("Unknown homepage masking guard")
    return html,report

def main():
    target=Path("lennar_preview/index-phase8-candidate.html")
    html=target.read_text()
    def unavailable(url,name):
        raise RuntimeError("Optional brochure browser unavailable")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page()
            updated,report=update_candidate(html,lambda url,name:browser_fetch(page,url,name))
            browser.close()
    except Exception as e:
        updated,report=update_candidate(html,unavailable)
        report["browser_error"]=str(e)[:240]
    target.write_text(updated)
    Path("lennar_preview/coming-soon-prices-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
