import json,re
from pathlib import Path
from urllib.parse import urlsplit
from brochure_reconciliation import review_snapshot, match_existing_addresses

def main():
    audit=json.loads(Path("brochure-source-audit.json").read_text())
    html=Path("index.html").read_text()
    match=re.search(r"(?m)^const\s+D\s*=\s*",html)
    data=json.JSONDecoder().raw_decode(html[match.end():])[0]
    communities={c["id"]:c for c in data["c"]}
    results=[]
    for page in audit["pages"]:
        parts=urlsplit(page.get("url","")).path.rstrip("/").split("/")
        cid=parts[-2] if len(parts)>2 and parts[-1]=="brochure" else ""
        snapshot=review_snapshot(page)
        item={"community":page.get("community"),"id":cid,"verified":snapshot["verified"]}
        if not snapshot["verified"]:
            item["reason"]=snapshot["reason"]
        elif cid not in communities:
            item["new_community_review"]=snapshot["rows"]
        else:
            try:
                item.update(match_existing_addresses(snapshot["rows"],[h for h in data["h"] if h["cm"]==cid]))
            except ValueError as exc:
                item.update(verified=False,reason=str(exc))
        results.append(item)
    Path("brochure-discrepancies.json").write_text(json.dumps({"authorizes_removal":False,"communities":results},indent=2))
    print(json.dumps([{"community":x["community"],"verified":x["verified"],"matches":len(x.get("matches",[])),"unmatched_existing":len(x.get("unmatched_existing",[])),"unmatched_brochure":len(x.get("unmatched_brochure",[])),"reason":x.get("reason")} for x in results],indent=2))
if __name__=="__main__": main()
