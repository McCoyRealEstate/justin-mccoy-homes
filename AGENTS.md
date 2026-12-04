# Jus3D development standards

Apply these rules to all changes, including automatically generated communities, city pages, inventory listings, and future tools.

- Implement sitewide improvements in shared components, styles, or source generators, not individual generated pages. When separate templates remain, update and test every applicable template; prefer consolidating shared markup and behavior without disrupting inventory.
- Preserve the approved navy/gold design, responsive navigation, contact controls, typography, search panel, inventory count and freshness timestamp, right-aligned prices, status badges, centered specification icons, rounded cards, and complete property details controls where data exists. New tools inherit the shared design and navigation; do not force irrelevant controls onto unrelated pages.
- Keep stable property and community identifiers in structured data or data attributes, independent of visible labels. Never infer identity from presentation text. Preserve uncertainty warnings, held-removal safeguards, pricing disclaimers, canonical URLs, and source verification.
- Automatic community creation, retirement, restoration and inventory refresh must use current source templates and shared assets. Do not edit generated output as the permanent fix. Preserve existing SEO and nearby alternatives for retired communities.
- Before merging changes, inspect affected consumers and add targeted regression coverage for the actual changed behavior. Test representative existing and synthetic newly generated communities, desktop Chromium and mobile WebKit, including property details, search interactions, card alignment, banner contrast, and freshness behavior as applicable. Verify deployment identity and full regression results before declaring completion. Distinguish visible tour rendering from interactive playback; never claim unverified provider behavior.
- Preserve existing functionality and avoid unrelated changes. Document exceptions and unresolved verification explicitly. Do not introduce new features until requested regression gates are satisfied.

These are development requirements, not a claim that all existing components are already consolidated or that all listed tests already exist.

## Efficient delivery
Batch related changes into one atomic commit or PR before production publication. Live deployment regressions may cancel superseded runs for the same branch; preserve independent manual checks and never cancel inventory writes or active Pages publication merely to save time. Keep inventory refresh and generated pages on the current templates. Audit legacy files against actual build, runtime, workflow and recovery dependencies before removal; do not delete the inventory source or fallback safeguards. Use targeted checks for edits and retain full scheduled coverage.

## Inventory refresh recovery and next work
- Correct hourly refresh validation for current community photo hero (implemented; verify successful scheduled/push refresh and publication).
- Verify generated community pages inherit current templates, including banner, listing cards and property controls.
- Validate reusable repository cleanup guard; complete dependency review before deleting legacy code.
- Consolidate shared listing cards, then search and property details; preserve inventory identity and uncertainty safeguards.
- Do not begin Intelligent Home Finder until these gates are verified.

## Regression efficiency
Documentation-only and standalone preflight/cleanup-guard edits do not deploy. Scheduled browser regressions run daily, staggered at 08:00–08:35 UTC. Keep deployment-triggered checks until a verified change classifier can safely select affected tests; unknown changes must fail open to full coverage. Never infer a successful test from cancellation. Independent development may proceed against the last verified baseline.

Brand identity: Justin McCoy, New Home Consultant, Lennar Orlando Division. Jus3D.com is the domain, not the personal brand. Shared search styling belongs in assets/search-interface.css; generated community pages must inherit it without losing filter IDs, inventory counts or freshness safeguards.

## Translation regression gate
English, Brazilian Portuguese, Spanish and Simplified Chinese must remain available across public pages. Maintain reviewed copy in shared translation sources, not generated HTML. Every inventory candidate and assembled Pages artifact must pass four-language browser regression before writing or publishing; do not bypass the gate via targeted build classification. Test dynamic inventory labels and contact language intent, preserving property identifiers, prices, names and addresses. Audit coverage is not proof that every phrase is translated; add independently reviewed expectations as gaps are corrected.

## Buyer experience polish
Keep city community descriptions concise, buyer-focused and localized; retain crawlable community links and canonical/schema data. Keep the routine tour note off verified same-community tours, retain the cross-community model qualification, and preserve external link safety. Show one monthly CDD equivalent and a combined monthly HOA/CDD estimate without double-counting annual charges. Retain inventory timestamps and homesite-specific uncertainty warnings, not redundant generic community notices. Finder property-detail navigation must restore the prior search, recommendations and position on close without storing preferences outside the current tab. Test these behaviors before publication.

## Home Finder pagination
Display ten ranked recommendations initially and append ten more per Show More Homes click, including the final partial batch. Show displayed and total counts, localize controls, hide the button when exhausted, preserve exact-match versus alternative selection and inventory safeguards, reset pagination on a new search, and preserve expanded results and position when returning from property details. Browser-test a 76-match fixture, language switching, small result sets, final batch and expanded-result return on both browsers in the production gate.

## Organic growth foundation
Use first-party Search Console data for prioritization; do not claim a rank or traffic gain without measurements. Keep the approved homepage title, canonical URL, design, inventory and translations. Preserve buyer-focused, page-specific metadata in source generators across inventory refreshes; keep social snippets aligned with relevant page identity. Never advertise unavailable homes or fabricate incentives. Production regression checks must verify priority metadata and preserve sold-out handling.

## Comprehensive SEO gate
All public city/community routes, including future generated and inactive communities, need accurate unique titles and descriptions. Source reviewed snippets in seo_copy.py; future routes use truthful name/location fallbacks, not fabricated amenities or availability. Run sitewide_seo.py on the assembled Pages artifact and recheck before upload. Keep Realtor Resources discoverable; preserve noindex for personal/transactional tools and per-property share redirects. Require sitemap completeness, canonical identity, valid structured data, social metadata alignment, unique indexable snippets and crawlable reachability. Report image alt and heading gaps for correction without changing the approved design or inventing image descriptions. Use only free existing Search Console/GA4 data and existing workflows; no additional paid SEO research or rank checks.

## Local buyer content
Generate concise buyer context for each active and inactive community using only verified names, cities and current listing floor plans. Never use retired or unverified listing plans as evidence of availability. Link each community to its canonical city (or city directory when no active city route exists) and professional profile. Place the concise localized Community Overview section immediately below the hero, before inventory or nearby alternatives. Immediately after the active community property inventory (including Show More Homes), place its same-city community links, before the advisor/headshot and general city navigation. Keep inactive communities on their existing nearby-alternatives layout. Omit an empty same-city section. Keep inventory readily accessible and preserve translated city introductions. Style overview actions with the shared navy/gold palette; use navy outlined Share Home and gold outlined Compare Home in property dialogs. Preserve action destinations and mobile touch sizes. Translate new buyer guidance in all four languages, preserving plan names. Require generated route coverage and browser regression before publishing. No additional paid research.

## Professional search authority
Maintain one stable Person entity across indexable pages, with the canonical About page as the profile URL, actual Lennar employer, published professional social links and existing headshot. Keep every canonical page connected to that publisher and WebSite; retain local and inventory relationships. The About page should remain concise, factual and fully translated, with crawlable city and community links. Never claim unverified credentials, awards, reviews or rankings. Do not imply the independent website is the official Lennar corporate website.

About profile: retain the approved portrait, signature, biography, canonical metadata and contact destinations. Use the localized Guiding You Home biography heading. Render the city and community browse buttons after the signature/social/contact section (Email Justin, WhatsApp), before the universal footer. Preserve this ordering in all generated builds and verify it on desktop and mobile in all four languages.
