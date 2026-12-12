"""Recover stable listing metadata only from the last verified production baseline."""
import hashlib
import re
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit
from orlando_inventory_authority import PREFIX, STATUSES, public_price

MAX_METADATA_AGE = timedelta(days=7)

def listing_path(value):
    if not isinstance(value, str) or not value.strip():
        return ""
    parsed = urlsplit(value)
    if parsed.netloc and (parsed.scheme != "https" or parsed.netloc.lower() not in ("www.lennar.com", "lennar.com")):
        return ""
    path = parsed.path.strip("/").lower()
    if not path.startswith(PREFIX.strip("/") + "/"):
        if parsed.netloc or value.startswith("/"):
            return ""
        path = PREFIX.strip("/") + "/" + path
    return "/" + path

def address_key(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())

def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamp must have timezone")
    return dt

def recover_verified_home(lot, row, old, link, freshness, baseline_sha, now):
    """Return a copied listing and its original metadata timestamp, or None.
    Caller must first recheck the entire regional source and reject direct terminal conflicts.
    Price/status always come from the current regional row, never the prior record.
    """
    if not isinstance(old, dict) or not isinstance(freshness, dict):
        return None
    if freshness.get("verification_status") != "complete" or freshness.get("source_sha256") != baseline_sha:
        return None
    path = listing_path(row.get("url"))
    parts = path.strip("/").split("/")
    if len(parts) != 8 or parts[-1] != lot or listing_path(link) != path:
        return None
    if str(old.get("lot", "")).lower() != lot or old.get("cm") != parts[4]:
        return None
    if listing_path(old.get("collection_url")) != "/" + "/".join(parts[:-2]):
        return None
    address = address_key(row.get("address"))
    if not address or address in ("tbd", "tobedetermined", "comingsoon") or address != address_key(old.get("a")):
        return None
    if not old.get("pl") or any(type(old.get(k)) not in (int, float) or old[k] <= 0 for k in ("bd", "ba", "sq")):
        return None
    try:
        prior = freshness.get("metadata_reuse", {}).get(lot, freshness["verified_at"])
        age = now - timestamp(prior)
        if age < timedelta(0) or age > MAX_METADATA_AGE:
            return None
        status = STATUSES[row["status"]]
        price = public_price(row)
    except (KeyError, ValueError, TypeError, AttributeError):
        return None
    result = dict(old)
    was = row.get("wasPrice")
    result.update(s=status, p=price, w=was if status != "S" and type(was) is int and was >= price else price, miss=0)
    result.pop("brochure_price_verified", None)
    result.pop("regional_price_verified", None)
    if status == "S":
        result["np"] = 1
    else:
        result.pop("np", None)
    return result, prior
