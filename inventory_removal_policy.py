"""Brochure-authoritative availability and homesite-specific price policy."""
from decimal import Decimal, InvalidOperation

def removal_allowed(previous_status, *, brochure_complete=False, brochure_present=False):
    """Only a complete authoritative brochure snapshot can establish absence."""
    return previous_status in {"M", "U", "S", "C"} and brochure_complete is True and brochure_present is False

def verified_price(value, *, exact_homesite=False, brochure_complete=False):
    """Never substitute a plan price or a stale price for an unpublished price."""
    if not exact_homesite or not brochure_complete or isinstance(value, bool):
        return None
    try:
        price = Decimal(str(value).replace("$", "").replace(",", "").strip())
        if not price.is_finite() or not 100000 <= price <= 2000000 or price != price.to_integral_value():
            return None
        return int(price)
    except (InvalidOperation, ValueError, TypeError):
        return None
