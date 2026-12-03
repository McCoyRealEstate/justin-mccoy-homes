# Dynamic homesite pricing requirements

Operator guidance, 2026-12-03: sales within a collection can trigger price increases of $1,000–$5,000 on remaining homes.

- Re-read every available homesite on every successful refresh, including unchanged availability statuses and all collections.
- Accept verified current price increases and decreases equally; never extrapolate a collection-wide increase from a sale.
- Match the exact homesite and community; never use floorplan starting prices as listing prices.
- Re-read previous published price independently. Do not infer discounts from historical website prices.
- Coming Soon prices require fresh homesite-specific evidence; mask when not published or not verified.
- Preserve existing verified inventory on retrieval failure, report stale source coverage, and retry safely.
- Update all generated pages, search, comparison, favorites, mortgage estimates, structured data and all four languages from the same verified snapshot.
- Add regression cases for price-only increases, decreases, multiple changes within a collection, unchanged status, missing previous price, and source failures before production publication.
