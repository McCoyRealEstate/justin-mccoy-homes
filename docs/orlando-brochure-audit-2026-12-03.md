# Orlando brochure reconciliation — December 3, 2026

The audit reviewed 36 brochure directory entries. The browser audit verified rows for 23 communities and matched 126 homes against the previous production inventory. It returned incomplete coverage because some brochures had no homesite table and others displayed an access challenge. A supplemental check reconciled those gaps against the structured data served by the exact brochure and community URLs and Lennar’s Orlando promo inventory.

## Live inventory reconciliation

| Evidence | Homes |
|---|---:|
| Previous inventory matched to browser brochure rows | 126 |
| Brentwood homes matched to the brochure payload and promo inventory | 2 |
| Meadow Pointe M141 found in the brochure and added by the production refresh | 1 |
| Available homes confirmed by the operator without a current brochure row | 3 |
| Total verified live inventory after PR #93 | 132 |

The three operator-confirmed available homes are Sanctuary at Wellness Ridge 0035, Glades at Crossprairie 0109, and Westview 0401. Waterlin 0345 was absent from the brochure and removed after operator confirmation. The Lennar at Esplanade homes were included in the 126 browser matches and independently confirmed by the exact brochure and promo payloads.

The other 12 communities without matched rows had zero active homesite objects on the correctly routed brochure and community pages at review time. This includes prelaunch and sold-out communities. Hidden Ridge’s collection still carried an active label despite the sold-out brochure banner, zero active homesite objects, and the operator’s sold-out confirmation. These observations do not authorize removals.

## Coming Soon pricing review

The brochure displayed homesite prices for 16 listings that Jus3D.com currently masks. All 16 exact Lennar listings contained a structured Coming Soon price. Fifteen differed from the displayed brochure price and Wellness Ridge 1307 agreed. Structured field values can differ from public display prices. Keep these findings as read-only evidence pending verified publication logic and a fresh capture at release time.

| Community | Homesite | Displayed brochure price | Structured listing price |
|---|---|---:|---:|
| Hunt Club Groves | 0041 | $266,490 | $297,490 |
| Meadow Pointe | M147 | $437,490 | $462,490 |
| Pine Meadows | 0255 | $333,490 | $353,490 |
| Ranches at Lake McLeod | 1082 | $246,990 | $280,490 |
| Sanctuary at Wellness Ridge | 0029 | $448,490 | $453,490 |
| Sanctuary at Wellness Ridge | 0310 | $289,490 | $345,240 |
| Scenic Terrace | 1111 | $294,490 | $321,490 |
| Sugarloaf Ridge | 0182 | $500,240 | $529,490 |
| Sugarloaf Ridge | 0075 | $468,990 | $483,990 |
| The Glades at Crossprairie | 0099 | $430,390 | $455,390 |
| Waterlin | 0153 | $427,490 | $455,490 |
| Waterstone | 0556 | $317,490 | $350,490 |
| Wellness Ridge | 1274 | $557,990 | $577,990 |
| Wellness Ridge | 1307 | $552,340 | $552,340 |
| Westview | 0397 | $304,420 | $327,420 |
| Westview | 0445 | $388,530 | $410,030 |

## Verification records

- [Read-only brochure workflow](https://github.com/McCoyRealEstate/justin-mccoy-homes/actions/runs/47148162585/attempts/2)
- [Verified correction release](https://github.com/McCoyRealEstate/justin-mccoy-homes/pull/93)
- [Production inventory refresh](https://github.com/McCoyRealEstate/justin-mccoy-homes/actions/runs/47153571092)
- [Verified Pages build](https://github.com/McCoyRealEstate/justin-mccoy-homes/actions/runs/47153710650)
