"""Read-only comparison helpers; never publish or authorize removal."""
import re
from inventory_removal_policy import verified_price

STATUS = {"moveInReady": "M", "underConstruction": "U", "comingSoon": "S"}

def classify_missing_table(community, body):
    """Describe missing source evidence without treating it as inventory."""
    lines = [line.strip().casefold() for line in body.splitlines() if line.strip()]
    if "performing security verification" in lines:
        return "source_access_challenge"
    try:
        heading = lines.index(community.strip().casefold())
    except ValueError:
        return "unresolved_no_table"
    for label in lines[heading + 1:]:
        if label == "sold out":
            return "sold_out_candidate"
        if label == "coming soon":
            return "prelaunch_candidate"
        if label not in {"actively selling", "•"}:
            break
    return "unresolved_no_table"


def normalize_row(row):
    html = row.get("html", "")
    statuses = set(re.findall(r"BrochureHomesiteTable_(moveInReady|underConstruction|comingSoon)__", html))
    lines = [line.strip() for line in row.get("text", "").splitlines() if line.strip()]
    # A genuinely empty price cell can disappear from rendered innerText.
    if len(lines)==4 and statuses=={"comingSoon"} and re.search(r"\bbd\b",lines[1]):
        lines.insert(1,"")
    if len(statuses) != 1 or len(lines) != 5 or lines[0] != row.get("homesite"):
        raise ValueError("Unverified brochure row")
    prices = re.findall(r"\$[\d,]+", lines[1])
    return {"homesite": lines[0], "status": STATUS[statuses.pop()],
            "price": verified_price(prices[0], exact_homesite=True, brochure_complete=True) if prices else None,
            "previous_price": verified_price(prices[1], exact_homesite=True, brochure_complete=True) if len(prices)==2 else None,
            "details": lines[2], "plan": lines[3], "address": lines[4]}

def compare_community(brochure_rows, existing_rows):
    """Compare within one verified community, preserving leading zeroes."""
    def index(rows):
        result = {}
        for row in rows:
            key = str(row["homesite"]).strip().upper()
            if not key or key in result:
                raise ValueError("Missing or ambiguous homesite identifier")
            result[key] = row
        return result
    source, existing = index(brochure_rows), index(existing_rows)
    return {"brochure_only": sorted(source.keys()-existing.keys()),
            "existing_only_review": sorted(existing.keys()-source.keys()),
            "differences": [{"homesite": k, "field": field, "brochure": source[k].get(field),
                             "existing": existing[k].get(field)}
                            for k in sorted(source.keys() & existing.keys())
                            for field in ("status", "price")
                            if source[k].get(field) != existing[k].get(field)],
            "authorizes_removal": False}

def eligible_new_community(rows, *, community_verified=False):
    """Directory membership alone is never sufficient for publication."""
    return community_verified is True and any(
        row.get("status") in {"M", "U", "S"} and
        isinstance(row.get("homesite"), str) and bool(row["homesite"].strip())
        for row in rows
    )

def review_snapshot(page):
    """Normalize evidence without treating incomplete retrieval as empty inventory."""
    if page.get("error"):
        return {"verified": False, "rows": [], "reason": "retrieval_error"}
    try:
        rows = [normalize_row(row) for row in page.get("availability_rows", [])]
        compare_community(rows, [])
    except (ValueError, TypeError, KeyError):
        return {"verified": False, "rows": [], "reason": "invalid_or_duplicate_rows"}
    if not rows:
        return {"verified": False, "rows": [], "reason": "empty_inventory_not_verified"}
    return {"verified": True, "rows": rows, "authorizes_removal": False}

def match_existing_addresses(brochure_rows, existing_rows):
    """Read-only match within a single community; retain full source lot IDs."""
    def address_key(value):
        return " ".join(re.findall(r"[a-z0-9]+", str(value or "").casefold()))
    def index(rows, field):
        result = {}
        for row in rows:
            key = address_key(row.get(field))
            if not key or key in result:
                raise ValueError("Missing or ambiguous address")
            result[key] = row
        return result
    source = index(brochure_rows, "address")
    existing = index(existing_rows, "a")
    return {"matches": [{"lot": existing[k]["lot"], "homesite": source[k]["homesite"],
                         "status": source[k]["status"], "price": source[k]["price"],
                         "previous_price": source[k].get("previous_price")}
                        for k in sorted(source.keys() & existing.keys())],
            "unmatched_brochure": [source[k] for k in sorted(source.keys()-existing.keys())],
            "unmatched_existing": [existing[k]["lot"] for k in sorted(existing.keys()-source.keys())],
            "authorizes_removal": False}


# Structured evidence is intentionally separate from rendered brochure rows.
# It may corroborate availability for review, never public prices or removals.
def exact_orlando_community_url(url):
    from urllib.parse import urlsplit
    p = urlsplit(url or "")
    parts = p.path.strip("/").split("/")
    if p.scheme not in ("", "https") or (p.netloc and p.netloc.lower() not in ("www.lennar.com", "lennar.com")):
        raise ValueError("Not an official Lennar URL")
    if len(parts) != 5 or parts[:3] != ["new-homes", "florida", "orlando"] or parts[3] in ("promo", "brochure") or not all(parts):
        raise ValueError("Not an exact Orlando community route")
    return "/" + "/".join(parts)

def structured_active_lots(state, community_path, *, require_exact_community=True, allow_scoped_collections=False):
    active = {"MOVE_IN_READY", "UNDER_CONSTRUCTION", "COMING_SOON"}
    def resolve(x):
        return state.get(x["__ref"], {}) if isinstance(x, dict) and x.get("__ref") else (x if isinstance(x, dict) else {})
    def path(url):
        from urllib.parse import urlsplit
        u = urlsplit(url or "")
        if u.scheme not in ("", "https") or (u.netloc and u.netloc.lower() not in ("www.lennar.com", "lennar.com")):
            return ""
        return u.path.rstrip("/")
    objects = [x for x in state.values() if isinstance(x, dict)]
    if require_exact_community:
        scoped = scoped_community_objects(state, community_path)
        if not any(x["url"] == community_path for x in scoped) and not (allow_scoped_collections and scoped):
            raise ValueError("Exact community or verified scoped collection object missing")
    result = {}
    for x in objects:
        if x.get("__typename") != "HomesiteType" or x.get("status") not in active:
            continue
        plan = resolve(x.get("plan"))
        collection = resolve(plan.get("community"))
        route = path(collection.get("url"))
        if not route:
            raise ValueError("Active homesite has no verifiable community route")
        if route != community_path and not route.startswith(community_path + "/"):
            continue
        lot = str(x.get("lotid") or x.get("lot") or "").strip().lower()
        if not lot or (lot in result and result[lot] != x["status"]):
            raise ValueError("Missing or conflicting homesite identity")
        result[lot] = x["status"]
    return result

def corroborate_structured_availability(brochure_state, community_state, promo_state, community_url):
    route = exact_orlando_community_url(community_url)
    brochure = structured_active_lots(brochure_state, route, allow_scoped_collections=True)
    community = structured_active_lots(community_state, route, allow_scoped_collections=True)
    promo = structured_active_lots(promo_state, route, require_exact_community=False)
    # Coming Soon can be absent from promo. Require it to agree with the
    # exact brochure payload; all other listings need independent agreement.
    known = {**community, **brochure, **promo}
    for lot, status in known.items():
        sources = [x[lot] for x in (brochure, community, promo) if lot in x]
        if len(set(sources)) != 1 or lot not in community or (lot not in brochure and lot not in promo):
            raise ValueError("Structured sources disagree on active homesites")
        if status == "COMING_SOON" and lot not in brochure:
            raise ValueError("Coming Soon missing from brochure payload")
    return {"classification": "structured_active_corroborated" if known else "structured_zero_active_observed",
            "active_lots": known, "brochure_lots": brochure, "community_lots": community, "promo_lots": promo,
            "public_prices_verified": False, "authorizes_removal": False}


def community_label_key(name):
    return re.sub(r"[^a-z0-9]+", "", str(name or "").casefold())

def resolve_brochure_route(page, baseline_communities):
    """Bind successful directory navigation to its exact visible label.
    If navigation failed before reaching a brochure, use an unambiguous
    existing official route for diagnostics, never the last visited page."""
    from urllib.parse import urlsplit
    name = community_label_key(page.get("community"))
    url = page.get("url", "")
    path = urlsplit(url).path.rstrip("/")
    lines = {community_label_key(x) for x in page.get("text", "").splitlines() if x.strip()}
    if name and path.endswith("/brochure") and name in lines and page.get("classification") != "source_access_challenge":
        try:
            route = exact_orlando_community_url(url.rstrip("/").removesuffix("/brochure"))
            return route, "directory_navigation_and_visible_label"
        except ValueError:
            pass
    known = set()
    for c in baseline_communities:
        if name and community_label_key(c.get("n")) == name:
            try:
                known.add(exact_orlando_community_url(c.get("url")))
            except ValueError:
                pass
    if len(known) == 1:
        return known.pop(), "existing_official_community_route"
    raise ValueError("No unambiguous exact community route")

def scoped_community_objects(state, route):
    """Brochure payloads can contain collection objects without a masterplan."""
    from urllib.parse import urlsplit
    result = []
    for x in state.values():
        if not isinstance(x, dict) or x.get("__typename") != "CommunityType":
            continue
        u = urlsplit(x.get("url") or "")
        if u.scheme not in ("", "https") or (u.netloc and u.netloc.lower() not in ("www.lennar.com", "lennar.com")):
            continue
        p = u.path.rstrip("/")
        if p == route or p.startswith(route + "/"):
            result.append({"url": p, "name": x.get("name")})
    return result
