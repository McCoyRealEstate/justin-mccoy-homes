"""Read-only browser discovery; never authorizes inventory removal."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import TimeoutError, sync_playwright
from brochure_reconciliation import classify_missing_table

DIRECTORY="https://www.lennar.com/new-homes/florida/orlando/brochure"
def dismiss_consent(page):
    """Use the site's own consent controls; tolerate late banner rendering."""
    for selector in ("#onetrust-reject-all-handler", "#onetrust-accept-btn-handler", "#onetrust-close-btn-container button"):
        button=page.locator(selector).first
        if button.is_visible():
            button.click(timeout=5000)
            page.wait_for_timeout(500)
            return
    for label in ("Reject All", "Accept Cookies", "Accept All Cookies", "Accept All"):
        button=page.get_by_role("button",name=label,exact=True).first
        if button.is_visible():
            button.click(timeout=5000)
            page.wait_for_timeout(500)
            return

def safe_click(page, locator, timeout=10000):
    for attempt in range(3):
        dismiss_consent(page)
        try:
            locator.click(timeout=timeout)
            return
        except TimeoutError:
            if attempt==2: raise
            page.wait_for_timeout(1000)

def expand_view_controls(page):
    for _ in range(40):
        controls=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
        visible=[x for x in controls.all() if x.is_visible()]
        if not visible: break
        before=page.locator("body").inner_text()
        safe_click(page, visible[0], timeout=5000)
        page.wait_for_timeout(1500)
        if page.locator("body").inner_text()==before: break

def inspect_rows(page):
    # Select actual table rows, not price-dependent ancestors or arbitrary numbers.
    return page.locator("body").evaluate(r"""body => Array.from(
      body.querySelectorAll('[class*="BrochureHomesiteTable_gridRow__"]')
    ).filter(row=>row.getClientRects().length && row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]'))
    .map(row=>({
      homesite:row.querySelector('[class*="BrochureHomesiteTable_homesiteNumber__"]').innerText.trim(),
      text:row.innerText,
      html:row.outerHTML
    }))""")


def recover_structured_coverage(report):
    """Bounded, read-only requests for exact routes; never synthesize table rows."""
    import requests
    from lennar_source_payload import parse_source_state
    from lennar_source_retry import configure_source_session
    from brochure_reconciliation import resolve_brochure_route, scoped_community_objects, corroborate_structured_availability
    session=configure_source_session(requests.Session())
    session.headers.update({"User-Agent":"Mozilla/5.0 Chrome/131.0.0.0 Safari/537.36","Accept-Language":"en-US,en;q=0.9"})
    def fetch_exact(url):
        response=session.get(url,timeout=(8,20))
        response.raise_for_status()
        expected=urlsplit(url)
        actual=urlsplit(response.url)
        if actual.scheme!="https" or actual.hostname not in ("www.lennar.com","lennar.com") or actual.path.rstrip("/")!=expected.path.rstrip("/"):
            raise ValueError("Source redirected away from exact requested route")
        return parse_source_state(response.text)
    pending=[p for p in report["pages"] if p.get("error") or not p.get("availability_rows")]
    if not pending:
        return
    try:
        promo=fetch_exact(DIRECTORY.rsplit("/",1)[0]+"/promo/olhlen_nhc_inventory")
        if sum(isinstance(v,dict) and v.get("__typename")=="HomesiteType" and v.get("status") in ("MOVE_IN_READY","UNDER_CONSTRUCTION") for v in promo.values()) < 50:
            raise ValueError("Promo payload appears truncated")
    except Exception as exc:
        report["structured_fallback_error"]=str(exc)[:250]
        return
    html=Path("index.html").read_text()
    match=re.search(r"(?m)^const\s+D\s*=\s*",html)
    baseline=json.JSONDecoder().raw_decode(html[match.end():])[0]["c"]
    for page in pending:
        try:
            route,binding=resolve_brochure_route(page,baseline)
            root="https://www.lennar.com"+route
            page["structured_route"]={"url":root,"binding":binding}
            # If the provider challenges access, record it and do not attempt
            # to circumvent the challenge. Other official pages remain useful
            # evidence but cannot establish complete brochure coverage.
            if page.get("classification")=="source_access_challenge":
                from brochure_reconciliation import structured_active_lots
                community=fetch_exact(root)
                page["secondary_availability_review"]={
                    "community_lots":structured_active_lots(community,route,allow_scoped_collections=True),
                    "promo_lots":structured_active_lots(promo,route,require_exact_community=False),
                    "public_prices_verified":False,"authorizes_removal":False}
                raise ValueError("Brochure access challenge; secondary evidence only")
            brochure=fetch_exact(root+"/brochure")
            community=fetch_exact(root)
            page["structured_identity"]={"brochure":scoped_community_objects(brochure,route),
                                         "community":scoped_community_objects(community,route)}
            page["structured_evidence"]=corroborate_structured_availability(brochure,community,promo,root)
        except Exception as exc:
            page["structured_error"]=str(exc)[:250]

def main():
    report={"authorizes_removal":False,"complete":False,"responses":[],"pages":[]}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page()
        def response(r):
            if r.request.resource_type not in ("xhr","fetch"): return
            try:
                if "json" not in r.headers.get("content-type",""): return
                data=r.json()
                def shape(x,depth=0):
                    if depth>=4: return type(x).__name__
                    if isinstance(x,dict): return {k:shape(v,depth+1) for k,v in list(x.items())[:40]}
                    if isinstance(x,list): return {"count":len(x),"sample":shape(x[0],depth+1) if x else None}
                    return type(x).__name__
                u=urlsplit(r.url)
                report["responses"].append({"host":u.hostname,"path":u.path,"status":r.status,"shape":shape(data)})
            except Exception: pass
        page.on("response",response)
        try:
            for attempt in range(3):
                try:
                    page.goto(DIRECTORY,wait_until="domcontentloaded",timeout=60000)
                    dismiss_consent(page)
                    page.get_by_text("Meadow Pointe",exact=True).first.wait_for(state="visible",timeout=25000)
                    break
                except Exception:
                    if attempt==2: raise
                    page.wait_for_timeout(2000*(attempt+1))
            expand_view_controls(page)
            directory_text=page.locator("body").inner_text()
            report["directory"]={"url":page.url,"title":page.title(),"text":directory_text}
            page.screenshot(path="brochure-directory.png",full_page=True)
            names=directory_text.split("All Communities",1)[-1].split("This website uses cookies",1)[0].splitlines()
            names=list(dict.fromkeys(n.strip() for n in names if n.strip()))
            report["community_names"]=names
            for name in names:
                try:
                    page.goto(DIRECTORY,wait_until="domcontentloaded",timeout=45000)
                    menu=page.get_by_text(name,exact=True).first
                    if not menu.is_visible():
                        expand_view_controls(page)
                    menu.wait_for(state="visible",timeout=20000)
                    safe_click(page,menu)
                    page.wait_for_url(lambda url: url.rstrip("/") != DIRECTORY and url.rstrip("/").endswith("/brochure"),timeout=20000)
                    dismiss_consent(page)
                    tab=page.get_by_text("Availability",exact=True).first
                    if tab.is_visible():
                        safe_click(page,tab,timeout=5000)
                    try:
                        page.get_by_text("Available Homesites",exact=True).first.wait_for(state="visible",timeout=12000)
                    except TimeoutError:
                        body=page.locator("body").inner_text()
                        classification=classify_missing_table(name, body)
                        report["pages"].append({"community":name,"url":page.url,"classification":classification,"availability_rows":[],"text":body[:12000],"error":"No homesite table; independent verification required"})
                        continue
                    expand_view_controls(page)
                    rows=inspect_rows(page)
                    report["pages"].append({"community":name,"url":page.url,"availability_rows":rows,"text":page.locator("body").inner_text()[:60000]})
                except Exception as exc:
                    body=page.locator("body").inner_text(timeout=5000)
                    report["pages"].append({"community":name,"url":page.url,"error":str(exc),"classification":classify_missing_table(name, body),"text":body[:12000]})
        finally:
            Path("brochure-source-audit.json").write_text(json.dumps(report,indent=2))
            print(json.dumps({"directory":report.get("directory",{}),"responses":[x for x in report["responses"] if x["host"]=="www.lennar.com" and not any(t in x["path"] for t in ("experiments","onetrust","auth/session"))][:40],"community_control":report.get("community_control"),"pages":[{"url":x["url"],"error":x.get("error"),"community":x.get("community"),"classification":x.get("classification"),"row_count":len(x.get("availability_rows",[])),"availability_rows":[{"homesite":y["homesite"],"text":y["text"],"status_classes":re.findall(r"BrochureHomesiteTable_(?:moveInReady|underConstruction|comingSoon|sold)__[A-Za-z0-9_]+",y["html"])} for y in x.get("availability_rows",[])],"availability_text":x.get("text","").split("Available Homesites")[-1][:12000]} for x in report["pages"]]},indent=2))
            browser.close()
    recover_structured_coverage(report)
    from brochure_reconciliation import review_snapshot
    report["public_table_coverage"] = sum(review_snapshot(p)["verified"] for p in report["pages"])
    report["structured_coverage"] = sum(bool(p.get("structured_evidence")) for p in report["pages"])
    report["unresolved_communities"] = [p["community"] for p in report["pages"] if not review_snapshot(p)["verified"] and not p.get("structured_evidence")]
    report["complete"] = bool(report["pages"]) and not report["unresolved_communities"]
    report["public_price_coverage_complete"] = bool(report["pages"]) and report["public_table_coverage"] == len(report["pages"])
    Path("brochure-source-audit.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({"public_table_coverage":report["public_table_coverage"],"structured_coverage":report["structured_coverage"],"unresolved_communities":report["unresolved_communities"],"public_price_coverage_complete":report["public_price_coverage_complete"],"structured_fallback":[{"community":p["community"],"route":p.get("structured_route"),"identity":p.get("structured_identity"),"secondary_review":p.get("secondary_availability_review"),"evidence":p.get("structured_evidence"),"error":p.get("structured_error")} for p in report["pages"] if p.get("structured_evidence") or p.get("structured_error")]},indent=2))
    if not report["complete"]: raise RuntimeError("Incomplete availability coverage; inspect audit artifact before reconciliation")
if __name__=="__main__": main()
