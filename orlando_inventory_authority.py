"""Pure exact-match gate for an independently verified Orlando search snapshot.

No cached/promo/brochure data may authorize public availability or price.
This module is deliberately not wired into production until source scope is verified.
"""
import re
from urllib.parse import urlsplit

STATUSES={"MOVE_IN_READY":"M","UNDER_CONSTRUCTION":"U","COMING_SOON":"S"}
PREFIX="/new-homes/florida/orlando/"

def metadata_is_active(row):
    """Secondary metadata never authorizes availability on its own."""
    return isinstance(row,dict) and row.get("status") in STATUSES

def public_price(row):
    price=row.get("price")
    formatted=row.get("formattedPrice")
    if formatted not in (None,""):
        if not isinstance(formatted,str) or not re.fullmatch(r"\$[1-9]\d{0,2}(?:,\d{3})+",formatted.strip()):
            raise ValueError("Unrecognized public price: "+str(formatted))
        price=int(formatted.strip()[1:].replace(",",""))
    if type(price) is not int or not 100000<=price<=2000000:
        raise ValueError("Missing or invalid public price")
    return price

def authority_rows(snapshot):
    if snapshot.get("complete") is not True or snapshot.get("scope")!="ORL":
        raise ValueError("Incomplete or unverified Orlando source")
    rows=snapshot.get("rows")
    if not isinstance(rows,list) or type(snapshot.get("total")) is not int or len(rows)!=snapshot["total"]:
        raise ValueError("Regional total mismatch")
    result={}
    for row in rows:
        lot=str(row.get("lot") or "").strip().lower()
        path=urlsplit(row.get("url") or "").path.rstrip("/").lower()
        price=public_price(row)
        if (not re.fullmatch(r"[a-z0-9]{8,}",lot) or lot in result
                or not path.startswith(PREFIX) or path.rsplit("/",1)[-1]!=lot
                or row.get("status") not in STATUSES
                or type(price) is not int or price<=0):
            raise ValueError("Invalid or duplicate regional listing: "+lot)
        result[lot]={**row,"price":price}
    return result

def reconcile(candidate,snapshot):
    source=authority_rows(snapshot)
    homes={}
    for h in candidate["h"]:
        lot=str(h.get("lot") or "").strip().lower()
        if lot in homes:raise ValueError("Duplicate candidate homesite: "+lot)
        homes[lot]=h
    missing=sorted(set(source)-set(homes))
    if missing:raise ValueError("Regional homes lack listing metadata: "+", ".join(missing))
    result=[]
    for lot,row in source.items():
        home=dict(homes[lot])
        old_status=home.get("s")
        home["s"]=STATUSES[row["status"]]
        home["p"]=row["price"]
        was=row.get("wasPrice")
        home["w"]=was if home["s"]!="S" and type(was) is int and was>=home["p"] else home["p"]
        home.pop("brochure_price_verified",None)
        home.pop("regional_price_verified",None)
        if home["s"]=="S":
            home["np"]=1
            home["regional_price_verified"]=home["p"]
        else:home.pop("np",None)
        result.append(home)
    return {**candidate,"h":result}

def assert_parity(candidate,snapshot):
    source=authority_rows(snapshot)
    candidate_lots=[str(h.get("lot") or "").strip().lower() for h in candidate["h"]]
    if len(set(candidate_lots))!=len(candidate_lots) or set(candidate_lots)!=set(source):
        raise ValueError("Published homesite set differs from source")
    for h in candidate["h"]:
        row=source[str(h["lot"]).strip().lower()]
        if h["p"]!=row["price"] or h["s"]!=STATUSES[row["status"]]:
            raise ValueError("Published price or status mismatch: "+h["lot"])
        if h["s"]=="S" and h.get("regional_price_verified")!=h["p"]:
            raise ValueError("Missing Coming Soon regional price evidence")
