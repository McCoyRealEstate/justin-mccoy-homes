"""Shared, fail-closed community lifecycle rules for every Lennar community.

A source outage never confirms a sale. The directory evidence must come from
successfully parsed, independently queried regional and promo sources.
"""
ACTIVE_STATES = frozenset(("M", "U", "S", "C"))
ACTIVE_AVAILABILITY = frozenset(("Move-in ready", "Under construction", "Coming soon"))

def community_source_absent(community_id, discovered_ids, promo_active_ids):
    """True only if the known community disappears from BOTH verified directories
    and no active listing is present in the independently parsed promo inventory.
    """
    return community_id not in discovered_ids and community_id not in promo_active_ids

def community_layout(homes):
    """Returning verified inventory automatically restores the regular layout."""
    return "active" if any(h.get("availability") in ACTIVE_AVAILABILITY for h in homes) else "still_interested"

def verified_removed_listing(item, community_id, source_absent):
    """A failed fetch or unverified page must never cause a home to disappear."""
    kind = item.get("classification")
    if kind == "lot_not_in_page_data":
        # Active communities can redirect still-available lots to their floor plans.
        return (source_absent.get(community_id) is True
                and item.get("http_status") == 200 and item.get("redirected") is True
                and item.get("matching_homesite_objects") == 0
                and item.get("final_path_matches_lot") is False)
    if kind == "absent_from_community_page":
        return (item.get("http_status") == 200
                and item.get("matching_homesite_objects") == 0
                and item.get("direct_listing_available") is False)
    # Some sold-out communities remove the original direct listing entirely.
    # Only a confirmed, explicit 404/410 combined with BOTH official directory
    # absences may retire an individual home; transient 5xx/429/timeouts never do.
    if kind == "listing_explicitly_sold":
        return (item.get("http_status") == 200 and item.get("matching_homesite_objects", 0) > 0
                and bool(item.get("statuses"))
                and all(str(x).upper() in {"SOLD","SOLD_OUT","CLOSED","DISCONTINUED","UNAVAILABLE"}
                        for x in item["statuses"]))
    if kind == "http_error" and source_absent.get(community_id, False):
        return item.get("http_status") in (404, 410)
    return False


def verified_masterplan_metadata(url, soup):
    """Validate identity and official monument from an already route-checked page."""
    import re
    from urllib.parse import urljoin, urlsplit
    path=urlsplit(url).path.rstrip("/").split("/")
    if len(path)!=6 or path[1:4]!=["new-homes","florida","orlando"]:
        return None
    normalize=lambda value:re.sub(r"[^a-z0-9]","",str(value).lower())
    names={h.get_text(" ",strip=True) for h in soup.find_all("h1")
           if normalize(h.get_text(" ",strip=True))==normalize(path[-1])}
    if len(names)!=1:return None
    name=next(iter(names))
    for img in soup.find_all("img"):
        alt=img.get("alt","")
        for raw in (img.get("src"),img.get("data-src")):
            if not raw:continue
            source=urljoin(url,raw)
            parsed=urlsplit(source)
            if (parsed.scheme=="https" and parsed.hostname in
                ("cdn.lennar.com","www.lennar.com","lennar.com","lennar.bynder.com")
                and "monument" in (source+" "+alt).lower()
                and normalize(name) in normalize(source+" "+alt)
                and "comingsoon" not in source.lower()):
                return name,source
    return None
