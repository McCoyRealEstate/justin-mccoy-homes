"""Read-only browser discovery; never authorizes inventory removal."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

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
    from playwright.sync_api import TimeoutError
    for attempt in range(3):
        dismiss_consent(page)
        try:
            locator.click(timeout=timeout)
            return
        except TimeoutError:
            if attempt==2: raise
            page.wait_for_timeout(1000)

def inspect_rows(page):
    # Match rendered leaf text, including numeric and alphanumeric homesites.
    return page.locator("body").evaluate(r"""body => {
      const text = body.innerText.split("Available Homesites").pop().split("\nTour\n")[0];
      const ids = new Set(text.split(/\n/).map(x=>x.trim()).filter(x=>/^[A-Z]{0,3}\d{2,6}$/.test(x)));
      return Array.from(body.querySelectorAll("*")).filter(e=>e.children.length===0 && ids.has(e.textContent.trim()) && e.getClientRects().length).map(e=>{
        let row=e;
        for(let i=0;i<6 && row.parentElement;i++){
          if(/\$[\d,]+/.test(row.innerText||"") && /\bbd\b/.test(row.innerText||"")) break;
          row=row.parentElement;
        }
        return {homesite:e.textContent.trim(),text:row.innerText,html:row.outerHTML.slice(0,8000)};
      });
    }""")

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
            for _ in range(40):
                controls=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
                visible=[x for x in controls.all() if x.is_visible()]
                if not visible: break
                before=page.locator("body").inner_text()
                safe_click(page, visible[0], timeout=5000)
                page.wait_for_timeout(1500)
                if page.locator("body").inner_text()==before: break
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
                    menu.wait_for(state="visible",timeout=20000)
                    safe_click(page,menu)
                    page.wait_for_url(lambda url: url.rstrip("/") != DIRECTORY and url.rstrip("/").endswith("/brochure"),timeout=20000)
                    dismiss_consent(page)
                    tab=page.get_by_text("Availability",exact=True).first
                    if tab.is_visible():
                        safe_click(page,tab,timeout=5000)
                    try:
                        page.get_by_text("Available Homesites",exact=True).first.wait_for(state="visible",timeout=12000)
                    except Exception:
                        body=page.locator("body").inner_text()
                        lines=[line.strip() for line in body.splitlines() if line.strip()]
                        heading=lines.index(name) if name in lines else -1
                        status=lines[heading+1].casefold() if heading>=0 and heading+1<len(lines) else ""
                        classification="sold_out_candidate" if status=="sold out" else ("prelaunch_candidate" if status=="coming soon" else "unresolved_no_table")
                        report["pages"].append({"community":name,"url":page.url,"classification":classification,"availability_rows":[],"text":body[:12000],"error":"No homesite table; independent verification required"})
                        continue
                    for _ in range(40):
                        controls=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
                        visible=[x for x in controls.all() if x.is_visible()]
                        if not visible: break
                        before=page.locator("body").inner_text()
                        safe_click(page,visible[0],timeout=5000)
                        page.wait_for_timeout(1000)
                        if page.locator("body").inner_text()==before: break
                    rows=inspect_rows(page)
                    report["pages"].append({"community":name,"url":page.url,"availability_rows":rows,"text":page.locator("body").inner_text()[:60000]})
                except Exception as exc:
                    report["pages"].append({"community":name,"url":page.url,"error":str(exc),"text":page.locator("body").inner_text()[:12000]})
        finally:
            Path("brochure-source-audit.json").write_text(json.dumps(report,indent=2))
            print(json.dumps({"directory":report.get("directory",{}),"responses":[x for x in report["responses"] if x["host"]=="www.lennar.com" and not any(t in x["path"] for t in ("experiments","onetrust","auth/session"))][:40],"community_control":report.get("community_control"),"pages":[{"url":x["url"],"error":x.get("error"),"community":x.get("community"),"classification":x.get("classification"),"row_count":len(x.get("availability_rows",[])),"availability_rows":[{"homesite":y["homesite"],"text":y["text"],"status_classes":re.findall(r"BrochureHomesiteTable_(?:moveInReady|underConstruction|comingSoon|sold)__[A-Za-z0-9_]+",y["html"])} for y in x.get("availability_rows",[])],"availability_text":x.get("text","").split("Available Homesites")[-1][:12000]} for x in report["pages"]]},indent=2))
            browser.close()
    if not report["pages"] or any(x.get("error") or not x.get("availability_rows") for x in report["pages"]): raise RuntimeError("Incomplete brochure coverage; inspect audit artifact before reconciliation")
if __name__=="__main__": main()
