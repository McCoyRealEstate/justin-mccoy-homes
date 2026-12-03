"""Candidate-only price overlay; requires a fresh verified community snapshot."""
from inventory_removal_policy import verified_price

def apply_price_overlay(home, evidence, *, snapshot_verified=False):
    result=dict(home)
    status=home.get("s")
    if status not in ("M","U","S","C"):
        return result
    # Unverified Coming Soon prices stay hidden; existing M/U prices are retained.
    if status in ("S","C"):
        result["np"]=1
    result.pop("brochure_price_verified",None)
    if not snapshot_verified or not evidence:
        return result
    lot = home.get("lot")
    source_lot = evidence.get("lot")
    if not isinstance(lot, str) or not lot.strip() or not isinstance(source_lot, str) or not source_lot.strip():
        return result
    if lot != source_lot or evidence.get("status") != ("S" if status == "C" else status):
        return result
    price=verified_price(evidence.get("price"),exact_homesite=True,brochure_complete=True)
    if price is None:
        return result
    result["p"]=price
    previous = verified_price(evidence.get("previous_price"), exact_homesite=True, brochure_complete=True)
    result["w"] = previous if previous is not None and previous >= price else price
    result.pop("np",None)
    result["brochure_price_verified"]=True
    return result
