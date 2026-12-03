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
            page.goto(DIRECTORY,wait_until="domcontentloaded",timeout=60000)
            page.wait_for_timeout(12000)
            dismiss_consent(page)
            for _ in range(40):
                controls=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
                visible=[x for x in controls.all() if x.is_visible()]
                if not visible: break
                before=page.locator("body").inner_text()
                safe_click(page, visible[0], timeout=5000)
                page.wait_for_timeout(1500)
                if page.locator("body").inner_text()==before: break
            menu=page.get_by_text("Meadow Pointe",exact=True)
            if menu.count() and menu.first.is_visible():
                report["community_control"]=menu.first.evaluate("(e)=>e.outerHTML.slice(0,3000)")
                safe_click(page, menu.first)
                page.wait_for_timeout(5000)
                dismiss_consent(page)
                tab=page.get_by_text("Availability",exact=True)
                if tab.count() and tab.first.is_visible(): safe_click(page, tab.first, timeout=5000)
                for _ in range(40):
                    more=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
                    visible=[x for x in more.all() if x.is_visible()]
                    if not visible: break
                    before=page.locator("body").inner_text()
                    safe_click(page, visible[0], timeout=5000)
                    page.wait_for_timeout(1000)
                    if page.locator("body").inner_text()==before: break
                report["pages"].append({"url":page.url,"community":"Meadow Pointe","text":page.locator("body").inner_text()[:60000], "availability_rows":inspect_rows(page)})
            links=page.locator("a[href]").evaluate_all("(xs)=>xs.map(x=>({text:x.innerText,url:x.href}))")
            report["directory"]={"url":page.url,"title":page.title(),"text":page.locator("body").inner_text()[:60000],"links":links}
            page.screenshot(path="brochure-directory.png",full_page=True)
            candidates=sorted({x["url"] for x in links if urlsplit(x["url"]).hostname=="www.lennar.com" and "/new-homes/florida/orlando/" in urlsplit(x["url"]).path and "brochure" in x["url"].lower() and x["url"].rstrip("/")!=DIRECTORY})
            for url in candidates[:100]:
                try:
                    page.goto(url,wait_until="domcontentloaded",timeout=45000)
                    page.wait_for_timeout(3000)
                    dismiss_consent(page)
                    tab=page.get_by_text("Availability",exact=True)
                    if tab.count() and tab.first.is_visible(): safe_click(page, tab.first, timeout=5000)
                    for _ in range(40):
                        more=page.get_by_text(re.compile(r"^view (more|all)$",re.I),exact=True)
                        visible=[x for x in more.all() if x.is_visible()]
                        if not visible: break
                        before=page.locator("body").inner_text()
                        safe_click(page, visible[0], timeout=5000)
                        page.wait_for_timeout(1000)
                        if page.locator("body").inner_text()==before: break
                    report["pages"].append({"url":page.url,"text":page.locator("body").inner_text()[:60000],"availability_rows":inspect_rows(page),"links":page.locator("a[href]").evaluate_all("(xs)=>xs.map(x=>({text:x.innerText,url:x.href}))")})
                except Exception as exc: report["pages"].append({"url":url,"error":str(exc)})
        finally:
            Path("brochure-source-audit.json").write_text(json.dumps(report,indent=2))
            print(json.dumps({"directory":report.get("directory",{}),"responses":[x for x in report["responses"] if x["host"]=="www.lennar.com" and not any(t in x["path"] for t in ("experiments","onetrust","auth/session"))][:40],"community_control":report.get("community_control"),"pages":[{"url":x["url"],"error":x.get("error"),"availability_rows":x.get("availability_rows",[]),"availability_text":x.get("text","").split("Available Homesites")[-1][:12000]} for x in report["pages"]]},indent=2))
            browser.close()
    if not report["pages"]: raise RuntimeError("No brochure links discovered; inspect rendered directory and network report")
if __name__=="__main__": main()
