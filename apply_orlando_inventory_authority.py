"""Apply verified regional source to the unpublished candidate; never write index.html."""
import json,re,hashlib
from pathlib import Path
from orlando_inventory_authority import authority_rows,reconcile,assert_parity
from targeted_coming_soon_prices import OLD_GUARD,NEW_GUARD

REGIONAL_GUARD='D.h.forEach(h => { if (h.s === "S" || h.s === "C") h.np = 1; if ((h.s === "S" || h.s === "C") && h.regional_price_verified === h.p && Number.isInteger(h.p) && h.p >= 100000 && h.p <= 2000000) delete h.np; });'
def data(html):
    m=re.search(r"(?m)^const\s+D\s*=\s*",html)
    if not m:raise ValueError("Missing candidate inventory constant")
    value,end=json.JSONDecoder().raw_decode(html[m.end():])
    return value,m.end(),m.end()+end
def key(h):return str(h["lot"]).strip().lower()
def main():
    root=Path("lennar_preview")
    snapshot=json.loads(Path("orlando-authority-snapshot.json").read_text())
    source=authority_rows(snapshot)
    target=root/"index-phase8-candidate.html"
    html=target.read_text()
    candidate,a,b=data(html)
    baseline,_,_=data(Path("index.html").read_text())
    result=reconcile(candidate,snapshot)
    assert_parity(result,snapshot)
    before={key(h):h for h in baseline["h"]}
    after={key(h):h for h in result["h"]}
    # Preserve display order for existing inventory and stable generated output.
    result["h"].sort(key=lambda h: next((i for i,x in enumerate(candidate["h"]) if key(x)==key(h)),len(candidate["h"])))
    html=html[:a]+json.dumps(result,separators=(",",":"),ensure_ascii=False)+html[b:]
    if html.count(REGIONAL_GUARD)!=1:
        matches=[g for g in (OLD_GUARD,NEW_GUARD) if html.count(g)==1]
        if len(matches)!=1:raise ValueError("Unknown homepage price guard")
        html=html.replace(matches[0],REGIONAL_GUARD,1)
    assert_parity(data(html)[0],snapshot)
    target.write_text(html)
    verified=[{"lot":h["lot"],"community":h["cm"],"price":h["p"],"source":snapshot["source_url"]} for h in result["h"] if h["s"]=="S"]
    # Existing city-page report contract retained; prices now come only from regional search.
    (root/"coming-soon-prices-report.json").write_text(json.dumps({"source":"Orlando public search","verified":verified,"masked":[],"errors":[]},indent=2))
    report={"passed":True,"source_url":snapshot["source_url"],"raw_total":snapshot["raw_total"],"floor_plan_count":snapshot["floor_plan_count"],"source_homes":len(source),"candidate_homes":len(after),"extra":[],"missing":[],"price_mismatches":[],"status_mismatches":[],"removed":sorted(set(before)-set(after)),"added":sorted(set(after)-set(before))}
    (root/"orlando-authority-report.json").write_text(json.dumps(report,indent=2))
    # Recompute publication report from actual final candidate rather than pre-authority counts.
    diff_path=root/"phase6-publish-diff.json"
    diff=json.loads(diff_path.read_text())
    diff.update(candidate_homes=len(after),coming_soon_count=len(verified),held_removals=[],
                removed=[{"lot":k,"address":before[k].get("a"),"community":before[k].get("cm"),"last_status":before[k].get("s"),"verification":"absent_from_complete_public_orlando_search"} for k in sorted(set(before)-set(after))],
                added=[{"lot":k,"address":after[k].get("a"),"community":after[k].get("cm"),"status":after[k].get("s")} for k in sorted(set(after)-set(before))],
                updated_count=sum(before[k]!=after[k] for k in set(before)&set(after)),
                candidate_sha256=hashlib.sha256(html.encode()).hexdigest())
    diff_path.write_text(json.dumps(diff,indent=2))
    print("FINAL ORLANDO PARITY "+json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
