import json,re
from brochure_price_overlay import apply_price_overlay
from pathlib import Path
from urllib.parse import urlsplit
from brochure_reconciliation import review_snapshot, match_existing_addresses

def reconcile(audit, data):
    communities={c["id"]:c for c in data["c"]}
    homes_by_community = {}
    for home in data["h"]:
        homes_by_community.setdefault(home["cm"], []).append(home)
    results=[]
    price_candidates=[]
    for page in audit["pages"]:
        parts=urlsplit(page.get("url","")).path.rstrip("/").split("/")
        cid=parts[-2] if len(parts)>2 and parts[-1]=="brochure" else ""
        snapshot=review_snapshot(page)
        item={"community":page.get("community"),"id":cid,"verified":snapshot["verified"]}
        if not snapshot["verified"]:
            item["reason"]=page.get("classification") or snapshot["reason"]
            if page.get("structured_evidence"):
                item["structured_evidence"]=page["structured_evidence"]
                item["structured_review_only"]=True
        elif cid not in communities:
            item["new_community_review"]=snapshot["rows"]
        else:
            try:
                existing = homes_by_community.get(cid, [])
                item.update(match_existing_addresses(snapshot["rows"],existing))
                by_lot={h["lot"]:h for h in existing}
                item["changes"]=[]
                for row in item["matches"]:
                    old=by_lot[row["lot"]]
                    proposed=apply_price_overlay(old,row,snapshot_verified=True)
                    if proposed.get("brochure_price_verified") and (old.get("np") or old.get("p")!=proposed.get("p") or old.get("w")!=proposed.get("w")):
                        price_candidates.append({"lot":row["lot"],"community":cid,"before":old,"after":proposed})
                    old_price=None if old.get("np") else old.get("p")
                    if old.get("s")!=row["status"] or old_price!=row["price"]:
                        item["changes"].append({"lot":row["lot"],"homesite":row["homesite"],"old_status":old.get("s"),"new_status":row["status"],"old_display_price":old_price,"new_price":row["price"]})
            except ValueError as exc:
                item.update(verified=False,reason=str(exc))
        results.append(item)
    verified_ids = {item["id"] for item in results if item["verified"]}
    unverified_inventory = {
        cid: sorted(home["lot"] for home in homes)
        for cid, homes in sorted(homes_by_community.items())
        if cid not in verified_ids
    }
    return {
        "authorizes_removal": False,
        "communities": results,
        "inventory_without_verified_brochure": unverified_inventory,
        "structured_review_communities": [item["id"] for item in results if item.get("structured_review_only")],
    }, price_candidates


def main():
    audit = json.loads(Path("brochure-source-audit.json").read_text())
    html = Path("index.html").read_text()
    match = re.search(r"(?m)^const\s+D\s*=\s*", html)
    data = json.JSONDecoder().raw_decode(html[match.end():])[0]
    report, price_candidates = reconcile(audit, data)
    results = report["communities"]
    print("Inventory without verified brochure coverage:", report["inventory_without_verified_brochure"])
    Path("brochure-price-candidates.json").write_text(json.dumps({"publish":False,"candidates":price_candidates},indent=2))
    print("Verified price overlay candidates:",len(price_candidates))
    Path("brochure-discrepancies.json").write_text(json.dumps(report,indent=2))
    print(json.dumps([{"community":x["community"],"verified":x["verified"],"matches":len(x.get("matches",[])),"changes":x.get("changes",[]),"unmatched_existing":len(x.get("unmatched_existing",[])),"existing_review_ids":x.get("unmatched_existing",[]),"unmatched_brochure":len(x.get("unmatched_brochure",[])),"brochure_review_rows":x.get("unmatched_brochure",[]),"reason":x.get("reason")} for x in results],indent=2))
if __name__=="__main__": main()
