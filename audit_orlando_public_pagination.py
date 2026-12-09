"""Read-only public search pagination and market-scope investigation."""
import copy,json,re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from orlando_inventory_authority import authority_rows

URL="https://www.lennar.com/new-homes/florida/orlando"
PREFIX="/new-homes/florida/"
STATUSES={"MOVE_IN_READY","UNDER_CONSTRUCTION","COMING_SOON"}
def is_plan_only(entry):
    if not isinstance(entry,dict) or "homesite" not in entry or entry["homesite"] is not None:
        return False
    plan=entry.get("plan")
    if not isinstance(plan,dict):return False
    return (plan.get("__typename")=="PlanType" and bool(re.fullmatch(r"p_\d+",str(plan.get("id",""))))
            and urlsplit(plan.get("url") or "").path.startswith(PREFIX+"orlando/")
            and (((plan.get("community") or {}).get("city") or {}).get("market") or {}).get("code")=="ORL")

def rows(search, unusual=None):
    result=[]
    for index,entry in enumerate(search.get("pagedHomesiteResults",[])):
        h=(entry.get("homesite") or {}) if isinstance(entry,dict) else {}
        lot=str(h.get("lotid") or "").strip().lower()
        path=urlsplit(h.get("url") or "").path.lower().rstrip("/")
        if not re.fullmatch(r"[a-z0-9]{8,}",lot) or not path.startswith(PREFIX) or path.rsplit("/",1)[-1]!=lot:
            if unusual is None:
                raise ValueError("Invalid homesite identity: "+str((lot,path)))
            unusual.append({"index":index,"entry":entry})
            continue
        result.append({"lot":lot,"market":path.split("/")[3],"url":path,"status":h.get("status"),
                       "price":h.get("price"),"wasPrice":h.get("wasPrice"),"formattedPrice":h.get("formattedPrice"),
                       "address":h.get("address")})
    return result
def dismiss_cookie_consent(page):
    """Use the site's actual consent controls; never force-click through an overlay."""
    for selector in ("#onetrust-reject-all-handler",
                     "#onetrust-pc-sdk .save-preference-btn-handler",
                     "#close-pc-btn-handler",
                     "#onetrust-close-btn-container button"):
        button=page.locator(selector).first
        if button.is_visible():
            button.click(timeout=5000)
            break
    page.locator(".onetrust-pc-dark-filter").first.wait_for(state="hidden",timeout=10000)

def main(page_size=None):
    observations=[]
    errors=[]
    requests_seen=[]
    pagination_error=None
    authoritative={}
    source_total=None
    unusual_entries=[]
    plan_ids=set()
    unknown_entries=[]
    raw_slots=0
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page(viewport={"width":1440,"height":1000},locale="en-US",timezone_id="America/New_York")
        def capture(response):
            if urlsplit(response.url).path!="/api/graphql-light":return
            try:
                body=response.json()
                data=body.get("data",{}).get("filteredSearch")
                if not data or not data.get("pagedHomesiteResults"):return
                req=response.request.post_data_json
                variables=req.get("variables",{}) if isinstance(req,dict) else {}
                context=variables.get("context",{})
                if isinstance(req,dict):requests_seen.append((copy.deepcopy(req),data))
                observations.append({"context":context,"variables":variables,"operation":req.get("operationName") if isinstance(req,dict) else None,
                                     "total":data.get("totalHomesiteResults"),"isFallback":data.get("isFallback"),
                                     "rows":rows(data,[]),"map_count":len(data.get("homesiteMapResults") or []),
                                     "query":req.get("query") if isinstance(req,dict) else None})
            except Exception as exc:errors.append(str(exc)[:300])
        page.on("response",capture)
        attempts=[]
        for attempt in range(3):
            try:
                response=page.goto(URL,wait_until="domcontentloaded",timeout=60000)
                if response is None or response.status!=200 or urlsplit(page.url).path.rstrip("/")!=urlsplit(URL).path:
                    raise RuntimeError("Invalid source route")
                dismiss_cookie_consent(page)
                page.wait_for_function("() => /\\b\\d[\\d,]*\\s+available homes?\\b/i.test(document.body.innerText)",timeout=25000)
                page.wait_for_timeout(1500)
                break
            except Exception as exc:
                attempts.append({"attempt":attempt+1,"error":str(exc)[:400],"url":page.url})
                print("SOURCE LOAD RETRY "+json.dumps(attempts[-1]),flush=True)
                if attempt==2:
                    Path("orlando-pagination.json").write_text(json.dumps({"complete":False,"attempts":attempts,"observations":observations,"errors":errors},indent=2))
                    raise
                page.close()
                requests_seen.clear()
                observations.clear()
                errors.clear()
                page=browser.new_page(viewport={"width":1440,"height":1000},locale="en-US",timezone_id="America/New_York")
                page.on("response",capture)
        counts=[]
        def current_count():
            values=re.findall(r"\b(\d[\d,]*)\s+available homes?\b",page.locator("body").inner_text(),re.I)
            if len(set(values))!=1:raise RuntimeError("Ambiguous public result count "+str(values))
            return int(values[0].replace(",",""))
        def visible_lots():
            return page.evaluate("""() => [...new Set(Array.from(document.querySelectorAll('a[href]')).filter(a=>a.getClientRects().length && /Homesite #/i.test(a.innerText) && /\\/new-homes\\/florida\\/[^/]+\\/[^/]+\\/[^/]+\\/(?:[^/]+\\/){1,2}[a-z0-9]{8,}\\/?$/i.test(new URL(a.href).pathname)).map(a=>new URL(a.href).pathname.split('/').filter(Boolean).at(-1).toLowerCase()))]""")
        lots=set(visible_lots())
        counts.append(current_count())
        # Replay the exact unfiltered public browser request. Never guess a query.
        def initial():
            for req,data in requests_seen:
                v=req.get("variables") or {}
                context=v.get("context") or {}
                if (context.get("markets")==["ORL"] and not v.get("filters")
                        and context.get("after",0)==0 and type(context.get("first")) is int
                        and not context.get("cities") and not context.get("states")
                        and context.get("extendResultsToFullViewport") is False):
                    return req,data
        try:
            page.wait_for_timeout(1500)
            base=initial()
            if base is None:
                control=page.get_by_role("button",name="Load more homes",exact=True).first
                if control.is_visible():
                    dismiss_cookie_consent(page)
                    control.click(timeout=15000)
                    page.wait_for_timeout(2500)
                base=initial()
            if base is None:
                raise RuntimeError("No matching unfiltered first-page browser request; observed "+str([o.get("variables") for o in observations])[:1200])
            req,first=base
            context=req["variables"]["context"]
            total=first["totalHomesiteResults"]
            source_total=total
            if type(total) is not int or not 1<=total<=1000 or first.get("isFallback") is True:
                raise RuntimeError("Unexpected public search metadata")
            # A single request avoids unstable ordering between separate pages.
            # If the server limits page size, the exact slot checks below reject
            # the incomplete response and the next attempt uses normal paging.
            size=total if page_size=="all" else (context["first"] if page_size is None else min(context["first"],page_size))
            if type(size) is not int or not 1<=size<=1000:
                raise RuntimeError("Unexpected public search page size")
            for offset in range(0,total,size):
                if offset==0 and size==context["first"]:
                    data=first
                else:
                    payload=copy.deepcopy(req)
                    payload["variables"]["context"]["after"]=offset
                    payload["variables"]["context"]["first"]=size
                    response=page.request.post("https://www.lennar.com/api/graphql-light",data=payload,
                                               headers={"Content-Type":"application/json","Accept":"application/json","Referer":URL},timeout=45000)
                    if response.status!=200:raise RuntimeError("Public search HTTP "+str(response.status))
                    body=response.json()
                    if body.get("errors"):raise RuntimeError("GraphQL errors: "+str(body["errors"])[:300])
                    data=body.get("data",{}).get("filteredSearch") or {}
                unusual=[]
                batch=rows(data,unusual)
                raw_slots+=len(data.get("pagedHomesiteResults",[]))
                for entry in unusual:
                    unusual_entries.append({"offset":offset,**entry})
                    if is_plan_only(entry["entry"]):
                        plan_id=entry["entry"]["plan"]["id"]
                        if plan_id in plan_ids:raise RuntimeError("Duplicate floor plan: "+plan_id)
                        plan_ids.add(plan_id)
                    else:
                        unknown_entries.append({"offset":offset,**entry})
                        print("UNCLASSIFIED RESULT "+json.dumps({"offset":offset,**entry},default=str)[:5000],flush=True)
                if (data.get("totalHomesiteResults")!=total or data.get("isFallback") is True
                        or len(batch)+len(unusual)!=min(size,total-offset)):
                    raise RuntimeError("Incomplete public result page at offset "+str(offset)+": "+str(len(batch)))
                for row in batch:
                    if row["market"]!="orlando":raise RuntimeError("Unexpected non-Orlando market in strict query: "+row["market"])
                    if row["lot"] in authoritative:raise RuntimeError("Duplicate across pages: "+row["lot"])
                    authoritative[row["lot"]]=row
                if offset or size!=context["first"]:
                    observations.append({"context":{**context,"after":offset,"first":size},"variables":{**req["variables"],"context":{**context,"after":offset,"first":size}},"operation":req.get("operationName"),"total":total,"isFallback":data.get("isFallback"),"rows":batch,"map_count":len(data.get("homesiteMapResults") or []),"query":req.get("query")})
                print("PUBLIC PAGE "+json.dumps({"offset":offset,"rows":len(batch),"markets":dict(Counter(h["market"] for h in batch))}))
            if raw_slots!=total or len(authoritative)+len(unusual_entries)!=total:raise RuntimeError("Public total mismatch")
            print("COMPLETE PUBLIC API ENUMERATION "+str(total))
            print("IDENTIFIED HOMESITES "+str(len(authoritative))+" FLOOR PLANS "+str(len(plan_ids))+" UNKNOWN SLOTS "+str(len(unknown_entries)))
            if len(authoritative)+len(plan_ids)!=total or unknown_entries:
                raise RuntimeError("Search contains unclassified results")
            if any(h["status"] not in STATUSES for h in authoritative.values()):
                raise RuntimeError("Unexpected homesite status")
            print("FORMATTED PRICE DIFFERENCES "+json.dumps([h for h in authoritative.values() if h.get("formattedPrice") and h["formattedPrice"]!="$"+format(h["price"],",")],sort_keys=True))
            print("STRICT ORLANDO STATUS COUNTS "+json.dumps(dict(Counter(str(h["status"]) for h in authoritative.values())),sort_keys=True))
            print("STRICT ORLANDO PRICE COUNTS "+json.dumps(dict(Counter(str(h["status"])+(":priced" if type(h["price"]) is int and h["price"]>0 else ":unpriced") for h in authoritative.values())),sort_keys=True))
        except Exception as exc:
            pagination_error=str(exc)
            errors.append(pagination_error)
        counts.append(current_count())
        lots.update(visible_lots())
        browser.close()
    all_rows={}
    conflicts=[]
    for o in observations:
        for row in o["rows"]:
            if row["lot"] in all_rows and all_rows[row["lot"]]!=row:conflicts.append(row["lot"])
            all_rows[row["lot"]]=row
    grouped=Counter(h["market"] for h in all_rows.values())
    report={"displayed_counts":counts,"visible_lots":sorted(lots),"market_counts":dict(grouped),
            "api_unique":len(all_rows),"api_only":sorted(set(all_rows)-lots),"dom_only":sorted(lots-set(all_rows)),
            "conflicts":sorted(set(conflicts)),"errors":errors,"pagination_error":pagination_error,"observations":observations,
            "strict_source_total":source_total,"strict_unique":len(authoritative),
            "raw_slots":raw_slots,"unclassified_count":len(unknown_entries),"unclassified_entries":unknown_entries,"plan_count":len(plan_ids),
            "strict_status_counts":dict(Counter(str(h["status"]) for h in authoritative.values())),
            "strict_rows":sorted(authoritative.values(),key=lambda h:h["lot"]),
            "orlando_rows":sorted((h for h in all_rows.values() if h["market"]=="orlando"),key=lambda h:h["lot"])}
    Path("orlando-pagination.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ("observations","orlando_rows","visible_lots","strict_rows","unclassified_entries")},indent=2))
    print("ORLANDO PAGINATION SUMMARY "+json.dumps({"observations":[{k:v for k,v in o.items() if k not in ("query","rows")}|{"rows":len(o["rows"]),"markets":dict(Counter(h["market"] for h in o["rows"]))} for o in observations],"orlando_statuses":dict(Counter(h["status"] for h in report["orlando_rows"])),"orlando_lots":[h["lot"] for h in report["orlando_rows"]],"orlando_coming_soon":[h for h in report["orlando_rows"] if h["status"]=="COMING_SOON"]},sort_keys=True))
    if not observations or len(set(counts))!=1 or errors or source_total!=raw_slots or unknown_entries or len(authoritative)+len(plan_ids)!=source_total:raise RuntimeError("Incomplete or unclassified strict Orlando enumeration; diagnostic only")
    snapshot={"complete":True,"scope":"ORL","total":len(authoritative),"raw_total":source_total,
              "floor_plan_count":len(plan_ids),"source_url":URL,"rows":report["strict_rows"]}
    authority_rows(snapshot)
    Path("orlando-authority-snapshot.json").write_text(json.dumps(snapshot,indent=2))
if __name__=="__main__":
    # A shifting sort order can duplicate a lot across pages. Never silently
    # deduplicate: that could hide a missing lot. Restart the entire snapshot
    # in a fresh browser. Prefer one atomic response, then normal and smaller pages.
    Path("orlando-authority-snapshot.json").unlink(missing_ok=True)
    for attempt,size in enumerate(("all",None,25),1):
        try:
            main(size)
            break
        except Exception as exc:
            print("FULL SNAPSHOT RETRY "+json.dumps({"attempt":attempt,"page_size":size,"error":str(exc)[:500]}),flush=True)
            Path("orlando-authority-snapshot.json").unlink(missing_ok=True)
            if attempt==3:raise
