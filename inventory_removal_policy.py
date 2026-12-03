"""Conservative removal policy for independently verified inventory sources."""

ACTIVE = {"MOVE_IN_READY", "UNDER_CONSTRUCTION", "COMING_SOON"}
SOLD = {"SOLD", "SOLD_OUT", "CLOSED", "DISCONTINUED", "UNAVAILABLE"}

def removal_allowed(previous_status, *, sheet_complete=False, brochure_complete=False,
                    sheet_present=False, brochure_present=False,
                    community_present=False, listing_statuses=()):
    """Missing data is not proof of absence. Positive active evidence wins."""
    statuses = {str(s).upper() for s in listing_statuses}
    if sheet_present or brochure_present or community_present or statuses & ACTIVE:
        return False
    if statuses and statuses <= SOLD:
        return True
    if previous_status in {"S", "C"}:
        return False
    return previous_status in {"M", "U"} and sheet_complete and brochure_complete
