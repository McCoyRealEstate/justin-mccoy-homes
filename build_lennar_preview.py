#!/usr/bin/env python3
"""Phase 4: generate an UNPUBLISHED Lennar HTML preview. Never edits index.html."""
import base64, collections, copy, datetime, hashlib, io, json, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageOps

BASE="https://www.lennar.com/new-homes/florida/orlando/"
INV=BASE+"promo/olhlen_nhc_inventory"
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"lennar_preview"
OUT.mkdir(exist_ok=True)
from lennar_source_payload import parse_source_state
from lennar_source_retry import configure_source_session
s=configure_source_session(requests.Session())
s.headers.update({"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"en-US,en;q=0.9"})
report={"mode":"DRY RUN; index.html never modified","utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"errors":[],"warnings":[]}

def fail(msg): raise RuntimeError(msg)
def line(text,key):
    m=re.search(r"(?m)^(const\s+"+re.escape(key)+r"\s*=\s*)",text)
    if not m: fail("Missing const "+key)
    value,end=json.JSONDecoder().raw_decode(text[m.end():])
    return value,(m.end(),m.end()+end)
def put(text,key,val):
    _,(a,b)=line(text,key)
    return text[:a]+json.dumps(val,separators=(",",":"),ensure_ascii=False)+text[b:]
def read(url):
    r=s.get(url,timeout=50);r.raise_for_status()
    st=parse_source_state(r.text)
    return st
def objects(st,kind):
    return [v for v in st.values() if isinstance(v,dict) and v.get("__typename")==kind]
def resolve(st,x):
    return st.get(x["__ref"],{}) if isinstance(x,dict) and x.get("__ref") else (x if isinstance(x,dict) else {})
def coll(st,h):
    plan=resolve(st,h.get("plan"))
    return resolve(st,plan.get("community")).get("url","")
def canon(url):
    return urlparse(urljoin(BASE,url or "")).path.rstrip("/").lower()
def lot(h):return str(h.get("lotid") or h.get("lot") or "").strip().lower()
def cmid(url):
    a=canon(url).split("/")
    # /new-homes/florida/orlando/{city}/{community}/{collection}
    try:
        i=a.index("orlando")
        return a[i+2]
    except (ValueError,IndexError):return ""
def photo(h):
    e=h.get("elevationImage") or {}
    return (e.get("image") or {}).get("url","") if isinstance(e,dict) and isinstance(e.get("image"),dict) else ""
def safephoto(url):
    return bool(url) and "comingsoon" not in url.lower() and urlparse(urljoin("https://cdn.lennar.com/",url)).hostname in ("cdn.lennar.com","www.lennar.com","lennar.com","lennar.bynder.com")
def image_data(url):
    u=urljoin("https://cdn.lennar.com/",url)
    r=s.get(u,timeout=45,headers={"Referer":"https://www.lennar.com/"},stream=True)
    r.raise_for_status()
    data=r.raw.read(15_000_001)
    r.close()
    if len(data)>15_000_000:fail("Oversized image")
    with Image.open(io.BytesIO(data)) as src:
        src.load()
        im=ImageOps.exif_transpose(src).convert("RGB")
        if min(im.size)<100:fail("Small image")
        height=round(im.height*360/im.width)
        if not 80<=height<=2000:fail("Bad image aspect")
        im=im.resize((360,height),Image.Resampling.LANCZOS)
        buf=io.BytesIO()
        im.save(buf,format="JPEG",quality=62,optimize=True)
        binary=buf.getvalue()
    with Image.open(io.BytesIO(binary)) as check:check.verify()
    return "data:image/jpeg;base64,"+base64.b64encode(binary).decode()
def listing_url(h,full):
    u=h.get("url") or ""
    path=canon(u)
    prefix=canon(BASE)+"/"
    if not path.startswith(prefix) or path.split("/")[-1]!=full: fail("Unverified listing URL for "+full)
    return path[len(prefix):]
def verified_community_page(url):
    """Metadata fallback only on the exact official community route."""
    response=s.get(url,timeout=50)
    response.raise_for_status()
    if urlparse(response.url).hostname not in ("www.lennar.com","lennar.com") or canon(response.url)!=canon(url):
        fail("Community source redirected: "+url)
    state=parse_source_state(response.text)
    soup=BeautifulSoup(response.text,"html.parser")
    return state,soup

def community_metadata(url,state,soup):
    matches=[o for o in objects(state,"CommunityType") if canon(o.get("url"))==canon(url)]
    if len(matches)==1:
        obj=matches[0]
        name=obj.get("name")
        hero=obj.get("heroImage") or {}
        image=hero.get("url","")
        if name and safephoto(image) and "monument" in (image+" "+str(hero.get("alt",""))).lower():
            return name,image
    # Masterplan pages may expose collections instead of a root CommunityType.
    # Require the exact official page heading and an explicitly labeled monument.
    from community_lifecycle import verified_masterplan_metadata
    result=verified_masterplan_metadata(url,soup)
    if result is None:fail("Unverified new community metadata: "+url)
    return result

def safe_num(x,default=None):
    if x is None:return default
    try:
        return float(x) if isinstance(x,str) and "." in x else int(x)
    except (ValueError,TypeError):return default

try:
    original=(ROOT/"index.html").read_text(encoding="utf-8")
    D,_=line(original,"D"); LU,_=line(original,"LU")
    PH,_=line(original,"PH"); HIMG,_=line(original,"HIMG"); PLANPH,_=line(original,"PLANPH")
    IMG,_=line(original,"IMG")
    for name,value in (("D",D),("LU",LU),("HIMG",HIMG),("PLANPH",PLANPH),("IMG",IMG)):
        if not isinstance(value,dict):fail(name+" should be an object")
    if not isinstance(PH,list):fail("PH should be array")
    before=copy.deepcopy(D)
    from audit_community_sources import read as audit_read, candidates
    directory, soup = audit_read(BASE.rstrip("/"))
    discovered = candidates(directory,soup)
    promo_directory,promo_soup=audit_read(INV)
    regional_candidates=set(discovered)
    promo_candidates=candidates(promo_directory,promo_soup)
    discovered |= promo_candidates
    authority_path=ROOT/"orlando-authority-snapshot.json"
    authority=None
    if authority_path.exists():
        from orlando_inventory_authority import authority_rows
        authority=authority_rows(json.loads(authority_path.read_text()))
        discovered |= {BASE+"/".join(row["url"].strip("/").split("/")[3:5]) for row in authority.values()}
    report["community_discovery"]={"regional_count":len(regional_candidates),"promo_count":len(promo_candidates),"combined_count":len(discovered),"regional_only":sorted(regional_candidates-promo_candidates),"promo_only":sorted(promo_candidates-regional_candidates),"baseline_count":len(D["c"])}
    print("COMMUNITY DISCOVERY "+json.dumps(report["community_discovery"],sort_keys=True))
    if len(discovered)<max(10,len(D["c"])//2):fail("Community discovery appears truncated")
    known = {cmid(c["url"]) for c in D["c"]}
    report["community_additions"]=[]
    verified_new_pages={}
    for url in sorted(discovered):
        cid=cmid(url)
        if cid in known: continue
        state,soup=verified_community_page(url)
        name,image=community_metadata(url,state,soup)
        verified_new_pages[cid]=state
        D["c"].append({"id":cid,"n":name,"url":url,"city":url.rstrip("/").split("/")[-2].replace("-"," ").title()})
        IMG[cid]=image_data(image)
        known.add(cid)
        report["community_additions"].append(cid)
    # Never delete community metadata. A sold-out page must keep its URL, image,
    # SEO identity and a path back to active status when a home returns.
    from community_lifecycle import community_source_absent
    report["community_removal_candidates"]=[]
    report["community_removals"]=[]
    report["community_source_absent"]=[]
    discovered_ids={cmid(u) for u in discovered}
    promo_active_ids={cmid(coll(promo_directory,h)) for h in objects(promo_directory,"HomesiteType") if h.get("status") in ("MOVE_IN_READY","UNDER_CONSTRUCTION","COMING_SOON")}
    for c in D["c"]:
        cid=c["id"]
        absent=community_source_absent(cid,discovered_ids,promo_active_ids)
        report["community_removal_candidates"].append({"community":cid,"source_absent":absent,"removed":False})
        if absent:report["community_source_absent"].append(cid)
    report["community_source_unavailable"]=[]
    communities={c["id"]:c for c in D["c"]}
    oldhomes={lot(h):h for h in D["h"]}
    if len(oldhomes)!=len(D["h"]):fail("Duplicate baseline lot IDs")
    available_old={k for k,h in oldhomes.items() if h.get("s") not in ("S","C")}
    soon_old={k for k,h in oldhomes.items() if h.get("s") in ("S","C")}
    st=read(INV)
    available=[h for h in objects(st,"HomesiteType") if h.get("status") in ("MOVE_IN_READY","UNDER_CONSTRUCTION")]
    if len(available)<max(50,len(available_old)*.5):fail("Inventory appears truncated")
    if len({lot(h) for h in available})!=len(available):fail("Duplicate source lots")
    page_states={}
    fees={}
    collection_amenities={}
    report["ownership_field_audit"]={}
    soon={}
    report["monument_updates"]=[]
    report["monument_retained"]=[]
    for c in D["c"]:
        # A community can disappear from Lennar's site once the final home sells.
        # Only skip an unreadable page when BOTH successfully parsed official
        # directories omit it AND the promo feed has no active homes there.
        absent=c["id"] in report["community_source_absent"]
        try:
            state=verified_new_pages[c["id"]] if c["id"] in verified_new_pages else read(c["url"])
        except Exception as exc:
            if not absent:raise
            report["community_source_unavailable"].append({"community":c["id"],"reason":str(exc)[:150]})
            continue
        ch=objects(state,"HomesiteType")
        if not ch and c["id"] not in verified_new_pages and not any(cmid(o.get("url"))==c["id"] for o in objects(state,"CommunityType")):
            if not absent:fail("Community page unverified: "+c["id"])
            report["community_source_unavailable"].append({"community":c["id"],"reason":"No matching official community or homesite object"})
            continue
        page_states[c["id"]]=state
        exact=[o for o in objects(state,"CommunityType") if cmid(o.get("url"))==c["id"]]
        exact.sort(key=lambda o: (canon(o.get("url"))!=canon(c["url"]),len(canon(o.get("url"))),canon(o.get("url"))))
        monument=None
        for obj in exact:
            info=resolve(state,obj.get("amenityInfo"))
            names=[]
            for item in info.get("amenities") or []:
                item=resolve(state,item)
                name=item.get("name")
                if isinstance(name,str) and name.strip() and name.strip() not in names:names.append(name.strip())
            collection_amenities[canon(obj.get("url"))]=names
            report.setdefault("amenity_collection_audit",{})[canon(obj.get("url"))]={"names":names,"availability_status":"not_independently_confirmed"}
            report.setdefault("community_feature_audit",{})[canon(obj.get("url"))]={key:{"type":type(value).__name__,"sample":str(value)[:500]} for key,value in obj.items() if re.search(r"amenit|feature|gallery|tour",key,re.I)}
            gallery=[obj.get("heroImage") or {}]+[(g.get("image") or {}) for g in (obj.get("heroGalleryImages") or []) if isinstance(g,dict)]
            for im in gallery:
                if not monument and isinstance(im,dict) and safephoto(im.get("url")) and "monument" in (str(im.get("url"))+" "+str(im.get("alt"))).lower():
                    monument=im["url"];break
        if monument:
            try:
                uri=image_data(monument)
                if IMG.get(c["id"])!=uri:
                    IMG[c["id"]]=uri
                    report["monument_updates"].append({"community":c["id"],"source":monument})
                else:
                    report.setdefault("monument_unchanged",[]).append(c["id"])
            except Exception as exc:
                report["monument_retained"].append({"community":c["id"],"reason":str(exc)[:120]})
        else:
            report["monument_retained"].append({"community":c["id"],"reason":"No explicitly identified monument in official hero gallery"})
        for obj in objects(state,"CommunityType"):
            url=canon(obj.get("url"))
            if url and cmid(url)==c["id"]:
                report["ownership_field_audit"][url]={k:v for k,v in obj.items() if re.search(r"hoa|assessment|cdd|tax|fee|frequency",k,re.I) and isinstance(v,(str,int,float,bool,type(None)))}
                fees[url]={"hoa":obj.get("hoaFee"),"tax":obj.get("taxRate"),"community":c["id"],"collection_name":obj.get("name"),"assessment":obj.get("developmentFee"),"hoa_monthly":obj.get("monthlyHoaFee"),"assessment_monthly":obj.get("monthlySpecialAssessmentFee")}
        for h in ch:
            if h.get("status")=="COMING_SOON":
                k=lot(h)
                if not k or (k in soon and soon[k][0]!=c["id"]):fail("Duplicate Coming Soon lot")
                soon[k]=(c["id"],h,state)
    report["source"]={"available":len(available),"coming_soon":len(soon),"communities":len(page_states),"fee_records":len(fees),"photo_urls":sum(safephoto(photo(h)) for h in available)}
    if len(page_states)+len(report["community_source_unavailable"])!=len(communities):fail("Unaccounted community source")
    if len(soon)<max(5,len(soon_old)*.5):fail("Coming Soon count unexpectedly low")
    # For this first full preview, do not remove ANY existing homes.
    D=copy.deepcopy(D);LU=copy.deepcopy(LU);PH=list(PH);HIMG=dict(HIMG);PLANPH=dict(PLANPH)
    newhomes={lot(h):h for h in D["h"]}
    added=changed=0
    photos_added=photo_failed=0
    photo_cache={}
    fee_unknown=[]
    source_lots=set()
    from verified_metadata_recovery import recover_verified_home
    try:
        baseline_freshness=json.loads((ROOT/"data/inventory-freshness.json").read_text())
    except (OSError,ValueError):
        baseline_freshness={}
    baseline_sha=hashlib.sha256((ROOT/"index.html").read_bytes()).hexdigest()
    report["metadata_reuse"]={}
    recovered_lots=set()

    entries=[(h,st,None) for h in available]+[(h,cs,cid) for cid,h,cs in soon.values()]
    if authority is not None:
        # Public search controls membership. Secondary sources supply metadata only.
        entries=[(h,ss,cid) for h,ss,cid in entries if lot(h) in authority]
        found={lot(h) for h,_,_ in entries}
        for k in sorted(set(authority)-found):
            row=authority[k]
            cid=cmid(row["url"])
            def exact(state):
                matches=[h for h in objects(state,"HomesiteType") if lot(h)==k and canon(h.get("url"))==canon(row["url"])]
                return matches[0] if len(matches)==1 else None
            # Only the complete regional snapshot authorizes membership, price
            # and status. A stale/missing detail page triggers a fresh snapshot.
            from orlando_inventory_authority import metadata_is_active
            try:
                state=read(urljoin(BASE,row["url"]))
                match=exact(state)
            except Exception as exc:
                state={}
                match=None
                report.setdefault("metadata_fetch_errors",[]).append({"lot":k,"reason":str(exc)[:200]})
            if match is not None and not metadata_is_active(match):
                report["retryable_inventory_transition"]={"lot":k,"reason":"Direct detail status conflicts with regional availability"}
                fail("Regional inventory transition: "+k)
            if match is None:
                # Re-use an exact active homesite object from a verified
                # community or directory only after a full regional recheck.
                if __import__("os").environ.get("LENNAR_METADATA_RECHECK")=="1":
                    for candidate in (page_states.get(cid,{}),directory,promo_directory,st):
                        item=exact(candidate)
                        if item is not None and metadata_is_active(item):
                            state,match=candidate,item
                            report.setdefault("secondary_metadata_recovery",[]).append(k)
                            break
            if match is None:
                if __import__("os").environ.get("LENNAR_METADATA_RECHECK")=="1":
                    secondary=[exact(candidate) for candidate in (page_states.get(cid,{}),directory,promo_directory,st)]
                    # Never reuse a baseline against explicit terminal/conflicting evidence.
                    if not any(item is not None and not metadata_is_active(item) for item in secondary):
                        recovered=recover_verified_home(k,row,oldhomes.get(k),LU.get(k),baseline_freshness,baseline_sha,datetime.datetime.now(datetime.timezone.utc))
                        if recovered is not None:
                            home,verified_at=recovered
                            if home != newhomes[k]:changed+=1
                            newhomes[k].update(home)
                            for field in ("np","brochure_price_verified","regional_price_verified"):
                                if field not in home:newhomes[k].pop(field,None)
                            source_lots.add(k)
                            recovered_lots.add(k)
                            report["metadata_reuse"][k]=verified_at
                            continue
                report["retryable_inventory_transition"]={"lot":k,"reason":"Exact direct homesite metadata unavailable"}
                fail("Cannot retrieve exact public homesite metadata: "+k)
            entries.append((match,state,cid))
        report["public_authority_metadata_coverage"]=len({lot(h) for h,_,_ in entries}|recovered_lots)
    for src,state,declared_cid in entries:
        k=lot(src); source_lots.add(k)
        col=canon(coll(state,src))
        cid=cmid(col)
        if cid not in communities:fail("Unknown community/collection for "+k+": "+col)
        if declared_cid and cid!=declared_cid:fail("Coming Soon community mismatch for "+k)
        url=listing_url(src,k)
        authoritative_status=authority[k]["status"] if authority is not None else src.get("status")
        is_soon=authoritative_status=="COMING_SOON"
        status="S" if is_soon else ("M" if authoritative_status=="MOVE_IN_READY" else "U")
        home=newhomes.get(k)
        if home is None:
            home={"lot":k,"cm":cid,"g":0,"miss":0}
            D["h"].append(home);newhomes[k]=home;added+=1
        else:
            if home["cm"]!=cid:fail("Existing home moved communities: "+k)
        old=copy.deepcopy(home)
        # Keep existing garage and any other non-source fields unchanged.
        plan=resolve(state,src.get("plan"))
        report.setdefault("property_feature_audit",{})[k]={"collection":col,"homesite":{key:value for key,value in src.items() if re.search(r"garage|story|stories|feature|nextgen|tour|floorplan|amenit",key,re.I) and isinstance(value,(str,int,float,bool,type(None)))},"plan":{key:value for key,value in plan.items() if re.search(r"garage|story|stories|feature|nextgen|tour|floorplan|amenit",key,re.I) and isinstance(value,(str,int,float,bool,type(None)))}}
        plan_url=plan.get("url") or canon(src.get("url")).rsplit("/",1)[0]
        report.setdefault("floorplan_source_audit",{})
        if plan_url not in report["floorplan_source_audit"]:
            report["floorplan_source_audit"][plan_url]={"collection":col,"lot":k,"plan_keys":list(plan),"homesite_keys":list(src),"plan_fields":{key:str(value)[:1800] for key,value in plan.items() if re.search(r"floor|garage|car|layout|story|stories|url|id",key,re.I)},"homesite_fields":{key:str(value)[:1000] for key,value in src.items() if re.search(r"floor|garage|car|layout|story|stories",key,re.I)}}
        changes={"a":src.get("address") or home.get("a"),"s":status,"bd":safe_num(src.get("beds"),home.get("bd")),"ba":safe_num(src.get("baths"),0)+.5*safe_num(src.get("halfBaths"),0),"sq":safe_num(src.get("sqft"),home.get("sq")),"pl":src.get("planName") or plan.get("name") or home.get("pl"),"miss":0}
        if not is_soon:
            price=authority[k]["price"] if authority is not None else safe_num(src.get("price"))
            if price is None or not 100000<=price<=2000000:fail("Invalid price "+k)
            changes["p"]=price
            changes["w"]=safe_num(src.get("wasPrice"),price) or price
        # Preserve Coming Soon price masking, including the original JS enforcement.
        if is_soon:changes["np"]=1
        else:changes.pop("np",None)
        home.update(changes)
        if not is_soon:home.pop("np",None)
        fee=fees.get(col)
        report.setdefault("ownership_lot_audit",{})[k]={"collection":col,"fields":{key:value for key,value in src.items() if re.search(r"hoa|assessment|cdd|tax|fee|frequency",key,re.I) and isinstance(value,(str,int,float,bool,type(None)))}}
        home["collection_url"]=col
        home["features"]={"stories":src.get("stories") if type(src.get("stories")) is int and 1<=src["stories"]<=4 else None,"amenities":collection_amenities.get(col,[])}
        home.pop("ownership",None)
        if fee and fee["community"]==cid:
            home["ownership"]={"source":col,"collection":fee["collection_name"],"hoa":fee["hoa"],"tax":fee["tax"],"assessment":fee["assessment"],"hoa_monthly":fee["hoa_monthly"],"assessment_monthly":fee["assessment_monthly"]}
            if fee["hoa"] is not None:home["hoa"]=fee["hoa"]
            else:home["hoa"]=None
            if fee["tax"] is not None:home["tax"]=fee["tax"]
            else:home.pop("tax",None)
        else:
            home["hoa"]=None;home.pop("tax",None)
            fee_unknown.append({"lot":k,"collection":col})
        LU[k]=url
        if home!=old:changed+=1
        if safephoto(photo(src)):
            source=photo(src)
            try:
                if source not in photo_cache:photo_cache[source]=image_data(source)
                uri=photo_cache[source]
                # Reuse identical image payloads, never overwrite prior entries.
                try:idx=PH.index(uri)
                except ValueError:
                    idx=len(PH);PH.append(uri);photos_added+=1
                HIMG[k]=idx
                pname=str(home.get("pl") or "").lower().strip()
                if pname:
                    PLANPH[cid+"|"+pname]=idx
            except Exception as exc:
                photo_failed+=1
                report["warnings"].append("Photo download failed for "+k+": "+str(exc)[:100])
    # Diagnostic only until the public regional result set and count have
    # been independently validated. Apollo cache presence alone does not prove
    # search membership or completeness (it may contain featured or cached homes).
    regional_rows=[]
    for h in objects(directory,"HomesiteType"):
        key=lot(h)
        url=canon(h.get("url"))
        if key and url.startswith(canon(BASE)+"/") and url.rsplit("/",1)[-1]==key:
            regional_rows.append({"lot":key,"status":h.get("status"),"url":url})
    regional_active={row["lot"] for row in regional_rows
                     if row["status"] in ("MOVE_IN_READY","UNDER_CONSTRUCTION","COMING_SOON")}
    root=directory.get("ROOT_QUERY",{})
    report["regional_inventory_audit"]={
        "url":BASE.rstrip("/"),
        "regional_homesite_object_count":len(objects(directory,"HomesiteType")),
        "regional_rows":sorted(regional_rows,key=lambda row:row["lot"]),
        "regional_active_lots":sorted(regional_active),
        "fresh_import_lots":sorted(source_lots),
        "regional_only":sorted(regional_active-source_lots),
        "import_only":sorted(source_lots-regional_active),
        "baseline_only":sorted(set(oldhomes)-regional_active),
        "root_query_fields":sorted(root) if isinstance(root,dict) else [],
        "authority_verified":False,
    }
    print("REGIONAL INVENTORY AUDIT "+json.dumps(report["regional_inventory_audit"],sort_keys=True))
    missing_existing=sorted(set(oldhomes)-source_lots)
    report["warnings"].append(str(len(missing_existing))+" existing homes absent from source; all retained pending separate verification") if missing_existing else None
    if photo_failed>max(3,int(len(available)*.10)):fail("Too many failed photo downloads")
    if len(fee_unknown)>3:fail("Too many unknown collection fees: "+str(len(fee_unknown)))
    if len({lot(h) for h in D["h"]})!=len(D["h"]):fail("Duplicate final lot IDs")
    if any(h["cm"] not in communities for h in D["h"]):fail("Orphaned community")
    if any(not isinstance(idx,int) or idx<0 or idx>=len(PH) for idx in HIMG.values()):fail("Invalid HIMG index")
    if any(not isinstance(idx,int) or idx<0 or idx>=len(PH) for idx in PLANPH.values()):fail("Invalid PLANPH index")
    for k,v in LU.items():
        if canon(v).split("/")[-1]!=str(k).lower():fail("Invalid listing link "+k)
    new=original
    for key,value in (("D",D),("LU",LU),("PH",PH),("HIMG",HIMG),("PLANPH",PLANPH),("IMG",IMG)):
        new=put(new,key,value)
    new=put(new,"IMPORTED",report["utc"])
    try:
        from zoneinfo import ZoneInfo
        date=datetime.datetime.now(ZoneInfo("America/New_York"))
    except Exception:date=datetime.datetime.now(datetime.timezone.utc)
    new=put(new,"UPDATED",date.strftime("%B %d, %Y").replace(" 0"," "))
    # Exact preservation of all non-data code and community monuments.
    sentinel="__DATA_CONSTANT__"
    def skeleton(txt):
        for key in ("D","LU","PH","HIMG","PLANPH","IMG","IMPORTED","UPDATED"):
            _,(a,b)=line(txt,key)
            txt=txt[:a]+sentinel+txt[b:]
        return txt
    if skeleton(original)!=skeleton(new):fail("Non-data HTML/JS changed")
    if line(new,"IMG")[0]!=IMG:fail("Community images changed")
    if 'if (h.s === "S" || h.s === "C") h.np = 1' not in new:
        fail("Coming Soon price-masking guard missing")
    if len(new)>20_000_000:fail("Preview HTML unusually large")
    report["result"]={"baseline_homes":len(oldhomes),"new_homes":len(D["h"]),"added":added,"changed":changed,"removed":0,"missing_existing_retained":missing_existing,"photos_new_in_library":photos_added,"photo_download_failures":photo_failed,"unknown_collection_fees":fee_unknown,"html_bytes":len(new),"original_sha256":hashlib.sha256(original.encode()).hexdigest(),"preview_sha256":hashlib.sha256(new.encode()).hexdigest(),"publish_performed":False}
    (OUT/"index-preview.html").write_text(new,encoding="utf-8")
    report["passed"]=True
except Exception as exc:
    report["errors"].append(str(exc))
    report["passed"]=False
(OUT/"preview-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False))
if not report["passed"]:sys.exit(1)
