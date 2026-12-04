"""Optional, read-only public Coming Soon price enrichment after core validation."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

OLD_GUARD='D.h.forEach(h => { if (h.s === "S" || h.s === "C") h.np = 1; });'
NEW_GUARD='D.h.forEach(h => { if (h.s === "S" || h.s === "C") h.np = 1; if ((h.s === "S" || h.s === "C") && h.brochure_price_verified === h.p && Number.isInteger(h.p) && h.p >= 100000 && h.p <= 2000000) delete h.np; });'
SOON=("S","C")
# Explicit, reviewed aliases only; the canonical public Sanctuary page uses the unsuffixed slug.
BROCHURE_ALIASES={"sanctuary-at-wellness-ridge2":"/new-homes/florida/orlando/clermont/sanctuary-at-wellness-ridge/brochure"}

class NoAvailability(Exception):
    """Verified brochure route has no visible Availability entry or homesite section."""

def valid_price(p):
    return type(p) is int and 100000 <= p <= 2000000

def key(s):
    return " ".join(re.findall(r"[a-z0-9]+",str(s or "").casefold()))

def route(c):
    u=urlsplit(c.get("url") or "")
    parts=u.path.strip("/").split("/")
    if u.scheme!="https" or u.netloc.lower() not in ("www.lennar.com","lennar.com") or len(parts)!=5 or parts[:3]!=["new-homes","florida","orlando"] or parts[-1]!=c.get("id"):
        raise ValueError("Invalid official community route")
    return "https://www.lennar.com"+BROCHURE_ALIASES.get(c["id"],u.path.rstrip("/")+"/brochure")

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
    report={"targeted_communities":[],"verified":[],"masked":[],"skipped_no_availability":[],"errors":[],"authorizes_removal":False}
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
            home_counts=Counter(str(h.get("lot",""))[-4:].upper() for h in data["h"] if h.get("cm")==cid)
            for h in homes:
                lot=str(h.get("lot",""))
                hs=lot[-4:].upper()
                address=key(h.get("a"))
                # TBD is permitted only on both sides, with a unique community-wide lot and exact nonempty plan.
                # Other placeholders and mismatched real addresses remain masked.
                plan=key(h.get("pl"))
                if (address!="tbd" and (not re.search(r"\d",address) or address.startswith("homesite"))) or not plan or len(lot)<5 or home_counts[hs]!=1:
                    continue
                matches=[x for x in rows if x["homesite"]==hs and key(x["address"])==address and key(x["plan"])==plan]
                if len(matches)!=1:
                    continue
                p=matches[0]["price"]
                h["p"]=h["w"]=p
                h["brochure_price_verified"]=p
                # Keep the stored mask for core reconciliation; only fresh evidence unlocks display.
                report["verified"].append({"lot":lot,"community":cid,"price":p,"source":url})
        except NoAvailability as e:
            report["skipped_no_availability"].append({"community":cid,"reason":str(e),"source":url})
        except Exception as e:
            report["errors"].append({"community":cid,"error":str(e)[:1000]})
    report["masked"]=[{"lot":h["lot"],"community":h["cm"]} for homes in groups.values() for h in homes if h.get("brochure_price_verified") != h.get("p") or not valid_price(h.get("p"))]
    return report

def first_visible(locator):
    return next((item for item in locator.all() if item.is_visible()),None)

def dismiss_consent(page):
    for selector in ("#onetrust-reject-all-handler","#onetrust-accept-btn-handler","#onetrust-close-btn-container button"):
        button=first_visible(page.locator(selector))
        if button is not None:
            button.click(timeout=5000)
            page.wait_for_timeout(300)
            return
    for label in ("Reject All","Accept Cookies","Accept All Cookies","Accept All"):
        button=first_visible(page.get_by_role("button",name=label,exact=True))
        if button is not None:
            button.click(timeout=5000)
            page.wait_for_timeout(300)
            return

def click_control(page,resolve):
    from playwright.sync_api import TimeoutError as BrowserTimeout
    for attempt in range(3):
        dismiss_consent(page)
        control=resolve()
        if control is None:
            return False
        try:
            # A text match may be a nested label; target its actual interactive ancestor.
            parent=control.locator("xpath=ancestor-or-self::*[self::button or self::a or @role='button'][1]")
            if parent.count()==1:
                control=parent
            control.scroll_into_view_if_needed(timeout=5000)
            control.click(timeout=5000)
            return True
        except BrowserTimeout:
            if attempt==2:
                raise
            page.wait_for_timeout(700)
    return False

def same_brochure_route(actual,expected):
    """Allow same-page navigation parameters, never a different origin or community path."""
    a,b=urlsplit(actual),urlsplit(expected)
    return (a.scheme.lower(),a.netloc.lower(),a.path.rstrip("/")) == (b.scheme.lower(),b.netloc.lower(),b.path.rstrip("/"))

def browser_fetch(page,url,name):
    from playwright.sync_api import TimeoutError as BrowserTimeout
    def check_route():
        if not same_brochure_route(page.url,url):
            actual=urlsplit(page.url)
            raise ValueError("Brochure redirected away from exact route: "+actual.scheme+"://"+actual.netloc+actual.path)
        if "performing security verification" in page.locator("body").inner_text(timeout=4000).casefold():
            raise ValueError("Provider access challenge")
    page.goto(url,wait_until="domcontentloaded",timeout=20000)
    check_route()
    page.get_by_text(name,exact=True).and_(page.locator(":visible")).first.wait_for(state="visible",timeout=8000)
    dismiss_consent(page)
    # Some upcoming or sold-out brochures legitimately have neither control nor table.
    # Wait for hydration before classifying absence; never infer a sale or remove inventory.
    tabs=page.get_by_text("Availability",exact=True)
    headings=page.get_by_text("Available Homesites",exact=True)
    try:
        page.wait_for_function("""() => Array.from(document.querySelectorAll('body *')).some(e => e.children.length === 0 && /^(Availability|Available Homesites)$/.test(e.textContent.trim()) && e.getClientRects().length && getComputedStyle(e).visibility === 'visible')""",timeout=6000)
    except BrowserTimeout:
        pass
    check_route()
    heading=first_visible(headings)
    tab=first_visible(tabs)
    if heading is None and tab is None:
        raise NoAvailability("No visible Availability control or Available Homesites section")
    if heading is None:
        # Click only when navigation is actually necessary; do not click an already open section.
        if not click_control(page,lambda:first_visible(tabs)):
            raise ValueError("Availability control disappeared before opening table")
        headings.first.wait_for(state="visible",timeout=10000)
        heading=first_visible(headings)
    check_route()
    if heading is None:
        raise ValueError("Availability navigation did not reveal a homesite section")
    heading.scroll_into_view_if_needed(timeout=5000)
    # Scope all expansion to the homesite section, never global brochure View More links.
    row_selector='[class*="BrochureHomesiteTable_gridRow__"]'
    section=heading.locator("xpath=ancestor::*[not(self::body) and not(self::html) and .//*[contains(@class,'BrochureHomesiteTable_gridRow__')]][1]")
    if section.count()!=1:
        try:
            page.locator(row_selector).first.wait_for(state="visible",timeout=5000)
        except BrowserTimeout:
            raise ValueError("Availability section present but homesite table unavailable")
    if section.count()!=1:
        raise ValueError("Cannot identify homesite table section")
    for _ in range(30):
        controls=section.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
        control=first_visible(controls)
        if control is None:
            break
        before=section.locator(row_selector+":visible").all_inner_texts()
        if not click_control(page,lambda:first_visible(controls)):
            break
        # Wait for asynchronous expansion, including tables with pre-rendered hidden rows.
        for _ in range(12):
            page.wait_for_timeout(400)
            check_route()
            after=section.locator(row_selector+":visible").all_inner_texts()
            if after!=before or first_visible(controls) is None:
                break
        if after==before and first_visible(controls) is not None:
            raise ValueError("Homesite table pagination did not expand")
        if first_visible(controls) is None:
            break
    else:
        raise ValueError("Homesite table pagination limit reached")
    check_route()
    return section.evaluate("""root => Array.from(root.querySelectorAll('[class*="BrochureHomesiteTable_gridRow__"]')).filter(row=>row.getClientRects().length && getComputedStyle(row).visibility === 'visible' && row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]')).map(row=>({homesite:row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]').innerText.trim(),text:row.innerText,html:row.outerHTML}))""")

def fetch_with_retry(browser,url,name,fetch=browser_fetch):
    """Retry a transient browser timeout once with a fresh page; do not retry
    a verified absence, route mismatch, or provider access challenge."""
    from playwright.sync_api import TimeoutError as BrowserTimeout
    for attempt in range(2):
        page=browser.new_page()
        try:
            return fetch(page,url,name)
        except BrowserTimeout:
            if attempt==1:
                raise
        finally:
            page.close()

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
            updated,report=update_candidate(html,lambda url,name:fetch_with_retry(browser,url,name))
            browser.close()
    except Exception as e:
        updated,report=update_candidate(html,unavailable)
        report["browser_error"]=str(e)[:240]
    target.write_text(updated)
    Path("lennar_preview/coming-soon-prices-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
