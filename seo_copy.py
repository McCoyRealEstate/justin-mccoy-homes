"""Reviewed search snippets for current communities and cities, with safe future-route fallbacks."""
CITY_DESCRIPTIONS = {
    "groveland": "Explore Lennar new construction homes in Groveland, FL. Compare Lake County communities, floor plans and current listings with Justin McCoy.",
    "minneola": "Browse Lennar new homes in Minneola, FL. Compare Lake County communities and floor plans, and arrange a private tour with Justin McCoy.",
    "haines-city": "Explore Lennar new construction homes in Haines City, FL. Compare Polk County communities, home designs and available listings with Justin McCoy.",
    "davenport": "Find Lennar new homes in Davenport, FL. Compare community locations, floor plans and property details with New Home Consultant Justin McCoy.",
    "st-cloud": "Explore Lennar new construction homes in St. Cloud, FL. Compare Osceola County communities, floor plans and listings with Justin McCoy.",
    "winter-haven": "Browse Lennar new homes in Winter Haven, FL. Compare Polk County communities and current listings, and arrange a tour with Justin McCoy.",
    "clermont": "Find Lennar new construction homes in Clermont, FL. Explore Lake County community guides, compare home layouts and discuss your next move with Justin McCoy.",
    "kissimmee": "Explore Lennar new homes in Kissimmee, FL. Compare Osceola County community locations, available listings and home designs before planning a visit.",
    "eustis": "Browse new construction in Eustis, FL, with Lennar New Home Consultant Justin McCoy. Explore Lake County floor plans and current home listings.",
    "dundee": "Discover Lennar new homes in Dundee, FL. Compare Polk County community guides, home designs and property details to plan your home search.",
    "eagle-lake": "Explore Lennar new construction homes in Eagle Lake, FL. Review Polk County floor plans and property details, and connect with Justin McCoy.",
    "edgewater": "Find Lennar new homes in Edgewater, FL. Explore Volusia County community information, home layouts and listings before arranging a private tour.",
    "lake-wales": "Considering new construction in Lake Wales, FL? Explore Lennar community guides, compare Polk County home designs and contact Justin McCoy."
}
COMMUNITY_DESCRIPTIONS = {
    "brentwood2": "Explore Brentwood by Lennar in Davenport, FL. Compare home designs, community information and current listings before arranging a private tour.",
    "bridgewalk": "Discover Lennar Bridgewalk in St. Cloud, FL. Review floor plans, property details and current new home listings with Justin McCoy.",
    "crosswinds": "Explore Crosswinds by Lennar in Haines City, FL. Compare home layouts and property listings, and ask Justin McCoy about private tours.",
    "grandview-townhomes": "Explore Grandview Townhomes by Lennar in Davenport, FL. Compare townhome layouts, listings and property details with Justin McCoy.",
    "groves-at-grenelefe": "Browse Lennar homes at Groves at Grenelefe in Haines City, FL. Review community information, home designs and current listings.",
    "hidden-ridge": "Explore Hidden Ridge by Lennar in Groveland, FL. Compare floor plans and community information and ask Justin McCoy about current availability.",
    "hunt-club-groves": "Discover Lennar Hunt Club Groves in Lake Wales, FL. Explore home designs, community details and listing information before planning your visit.",
    "knightsbridge": "Explore Knightsbridge by Lennar in Kissimmee, FL. Review new home listings, floor plans and property details with New Home Consultant Justin McCoy.",
    "lennar-at-esplanade": "Browse Lennar at Esplanade in Kissimmee, FL. Explore community information, home designs and property details before choosing which homes to tour.",
    "meadow-pointe": "Browse Meadow Pointe by Lennar in Groveland, FL. Explore new homes, compare floor plans and connect with Justin McCoy for a private tour.",
    "pine-meadows": "Explore Pine Meadows by Lennar in Eustis, FL. Review floor plans, current property listings and community information with Justin McCoy.",
    "providence": "Discover Lennar homes at Providence in Davenport, FL. Compare home designs and property details, and connect with Justin McCoy to plan your visit.",
    "ranches-at-lake-mcleod": "Explore Ranches at Lake McLeod by Lennar in Eagle Lake, FL. Compare floor plans and property listings with New Home Consultant Justin McCoy.",
    "reedy-isle": "Explore Reedy Isle by Lennar in Davenport, FL. Review floor plans, listing details and community information before arranging a private tour.",
    "sanctuary-at-wellness-ridge2": "Discover Sanctuary at Wellness Ridge by Lennar in Clermont, FL. Explore home designs and ask Justin McCoy about current availability and tours.",
    "scenic-terrace": "Browse Scenic Terrace by Lennar in Haines City, FL. Review home layouts and property listings, and plan a visit with Justin McCoy.",
    "serenity-at-peace-creek-reserve": "Explore Serenity at Peace Creek Reserve by Lennar in Winter Haven, FL. Compare new home floor plans and property details with Justin McCoy.",
    "sugarloaf-ridge": "Explore Sugarloaf Ridge by Lennar in Minneola, FL. Compare floor plans, property details and community information, and arrange a private tour.",
    "the-glades-at-crossprairie": "Discover The Glades at Crossprairie by Lennar in St. Cloud, FL. Review new home designs, property listings and community details.",
    "the-parks-at-edgewater": "Browse The Parks at Edgewater by Lennar in Edgewater, FL. Compare new home floor plans and current listings, and ask Justin McCoy about tours.",
    "villa-mar": "Explore Villa Mar by Lennar in Winter Haven, FL. Review community information and contact Justin McCoy about current or future availability.",
    "waterlin": "Explore Waterlin by Lennar in St. Cloud, FL. Compare new homes, floor plans and property details, and schedule a private tour with Justin McCoy.",
    "waterstone": "Explore Waterstone by Lennar in Groveland, FL. Review floor plans and property details, and connect with Justin McCoy to plan your new home search.",
    "wellness-ridge": "Discover Wellness Ridge by Lennar in Clermont, FL. Compare home designs, available listings and property details before planning a tour.",
    "westview": "Explore Westview by Lennar in Kissimmee, FL. Review new home listings and floor plans, and discuss your home search with Justin McCoy.",
    "woodland-ranch-estates": "Explore Woodland Ranch Estates by Lennar in Dundee, FL. Compare home designs, property details and current listings with Justin McCoy."
}

def city_search_title(city):
    from city_directory import city_label
    return 'New Construction Homes in '+city_label(city)+', FL | Lennar'

def community_search_title(name, city):
    from city_directory import city_label
    # Community search intent leads with the verified proper name; avoid repeating the brand.
    name=str(name).strip()
    brand='' if 'lennar' in name.casefold() else 'Lennar '
    return name+' | '+brand+'New Homes in '+city_label(city)+', FL'

# Reviewed official Lennar plan pages. Match community ID AND exact plan name;
# never infer a suite from bedroom count or advertise a sold-out floor plan.
NEXT_GEN_SOURCES = {
    ('meadow-pointe','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/groveland/meadow-pointe/classic-collection/mccartney',
    ('hidden-ridge','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/groveland/hidden-ridge/estate-collection/mccartney',
    ('hidden-ridge','discovery'): 'https://www.lennar.com/new-homes/florida/orlando/groveland/hidden-ridge/estate-collection/discovery',
    ('meadow-pointe','independence'): 'https://www.lennar.com/new-homes/florida/orlando/groveland/meadow-pointe/legacy-collection/independence',
    ('sugarloaf-ridge','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/minneola/sugarloaf-ridge/classic-collection/mccartney',
    ('waterlin','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/saint-cloud/waterlin/classic-collection/mccartney',
    ('providence','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/davenport/providence/classic-collection/mccartney',
    ('reedy-isle','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/davenport/reedy-isle/classic-collection/mccartney',
    ('ranches-at-lake-mcleod','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/eagle-lake/ranches-at-lake-mcleod/classic-collection/mccartney/26370721137',
    ('sanctuary-at-wellness-ridge2','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/clermont/sanctuary-at-wellness-ridge2/classic-collection/mccartney',
    ('westview','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/kissimmee/westview/classic-collection/mccartney',
    ('the-glades-at-crossprairie','mccartney'): 'https://www.lennar.com/new-homes/florida/orlando/saint-cloud/the-glades-at-crossprairie/classic-collection/mccartney',
}
NEXT_GEN_NAMES={'mccartney':'McCartney','discovery':'Discovery','independence':'Independence'}
def verified_nextgen_plans(homes):
    from community_lifecycle import ACTIVE_AVAILABILITY
    keys={(str(h.get('community_id','')),str(h.get('plan','')).strip().casefold())
          for h in homes if h.get('availability') in ACTIVE_AVAILABILITY}
    return sorted({NEXT_GEN_NAMES[plan] for community,plan in keys if (community,plan) in NEXT_GEN_SOURCES})

def city_description(slug, city, homes=()):
    # Callers provide only homes in this city. Materialize once because callers may pass a generator.
    homes=tuple(homes)
    if verified_nextgen_plans(homes):
        return 'Explore Lennar new homes in '+city+', FL, including verified Next Gen® floor plans for multigenerational living. Compare communities with Justin McCoy.'
    if any(h.get('availability')=='Move-in ready' for h in homes):
        return 'Explore Lennar new construction homes in '+city+', FL, including move-in ready homes. Compare current listings and arrange a tour with Justin McCoy.'
    return CITY_DESCRIPTIONS.get(slug, 'Explore Lennar new homes in '+city+', FL. Compare communities, floor plans and listings with Justin McCoy.')

def community_description(slug, name, city, inactive=False, homes=()):
    if inactive:
        return 'Interested in '+name+' in '+city+', FL? Explore nearby Lennar communities or contact Justin McCoy about future availability.'
    if verified_nextgen_plans(h for h in homes if h.get('community_id')==slug):
        from city_directory import city_label
        return 'Explore Lennar homes at '+name+' in '+city_label(city)+', FL, including Next Gen® floor plans for multigenerational living. Compare current listings.'
    return COMMUNITY_DESCRIPTIONS.get(slug, 'Explore Lennar new homes at '+name+' in '+city+', FL. Review floor plans and property details with Justin McCoy.')

# Public buyer context uses verified route identity and current listing names only.
# Never infer amenities, completion dates, prices or availability from floor plans.
# Stable official plan pages checked for the exact McCartney suite configuration.
# No dimensions, appliances, price or availability are inferred from the plan.
MCCARTNEY_GUIDE_COMMUNITIES=frozenset(('meadow-pointe','sugarloaf-ridge','waterlin','providence','reedy-isle','westview'))
def mccartney_buyer_answer(homes):
    from html import escape
    from community_lifecycle import ACTIVE_AVAILABILITY
    keys={str(h.get('community_id','')) for h in homes if h.get('availability') in ACTIVE_AVAILABILITY and str(h.get('plan','')).strip().casefold()=='mccartney'}
    if len(keys)!=1:return ''
    community=next(iter(keys))
    if community not in MCCARTNEY_GUIDE_COMMUNITIES:return ''
    source=NEXT_GEN_SOURCES[(community,'mccartney')]
    return ('<div data-nextgen-buyer-answer="true">'
            '<p class="sub"><strong>'+"What makes the McCartney Next Gen® design different?"+'</strong></p>'
            '<p class="sub">'+"The McCartney is a single-story home with a private suite for multigenerational living. The suite has its own entrance, living space, kitchenette, bedroom, bathroom and laundry area."+'</p>'
            '<p class="sub">'+"When comparing homes, check how the suite connects to the main living area, the space needed for daily activities and the features included with the specific homesite. Confirm current pricing and availability with Justin McCoy."+'</p>'
            '<p class="sub"><a href="'+escape(source,quote=True)+'" target="_blank" rel="noopener noreferrer">'+"View the official Lennar McCartney floor plan"+'</a></p></div>')

def community_buyer_context(name, city, city_route, homes=(), inactive=False):
    from html import escape
    from community_lifecycle import ACTIVE_AVAILABILITY
    from city_directory import city_label
    import re
    homes=tuple(homes)
    name=str(name).strip()
    city=city_label(city)
    e=lambda v:escape(str(v),quote=True)
    if city and name:
        intro=('Looking for alternatives to '+name+' in '+city+', Florida?' if inactive else
               'Explore new construction homes at '+name+' in '+city+', Florida.')
    else:
        intro='Explore nearby new homes with Justin McCoy.'
    advice=('Compare nearby communities and ask about future availability.' if inactive else
            'Review floor plans, construction status and estimated ownership costs before choosing a home to tour.')
    plans=sorted({str(h.get('plan') or '').strip() for h in homes
                  if h.get('availability') in ACTIVE_AVAILABILITY and str(h.get('plan') or '').strip()
                  and str(h.get('plan') or '').strip().casefold() not in ('home','new home','unknown','n/a','none')},key=str.casefold)
    examples=''
    if not inactive and plans:
        examples='<p class="sub"><span>Floor plan examples:</span> <span data-seo-plan-examples="true">'+e(', '.join(plans[:4]))+'</span></p>'
    nextgen=verified_nextgen_plans(homes) if not inactive else []
    if nextgen:
        examples+='<p class="sub" data-nextgen-context="true"><span>Next Gen® floor plans for multigenerational living:</span> <span data-seo-plan-examples="true">'+e(', '.join(nextgen))+'</span></p>'
    if not inactive:
        examples+=mccartney_buyer_answer(homes)
    return ('<section class="content local-search" id="community-buyer-context">'
            '<p class="sub">'+e(intro)+'</p><p class="sub">'+e(advice)+'</p>'+examples+'</section>')

def community_guide_actions(city, city_route):
    from html import escape
    from city_directory import city_label
    import re
    city=city_label(city)
    e=lambda v:escape(str(v),quote=True)
    href='/areas/'+city_route+'.html' if city_route and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',city_route) else '/areas/'
    link='Browse all Homes in '+city if href!='/areas/' else 'Browse by City'
    return ('<section class="content local-search" id="community-guide-actions">'
            '<nav class="city-links" aria-label="Community guides"><a href="'+e(href)+'">'+e(link)+'</a>'
            '<a href="/about/">Meet your New Home Consultant</a></nav></section>')


def city_inventory_answer(city, homes, community_links):
    """Summarize the same published snapshot as the city listings, without new claims."""
    from html import escape
    from city_directory import city_slug
    from collections import Counter
    ids={ident for ident,_ in community_links}
    listings={}
    for home in homes:
        if city_slug(home.get('city',''))!=city_slug(city) or home.get('community_id') not in ids:
            continue
        lot=str(home.get('lot') or '').strip()
        if not lot:continue
        # Never silently aggregate contradictory duplicates.
        if lot in listings and listings[lot]!=home:return ''
        listings[lot]=home
    if not listings:return ''
    groups=('Move-in ready','Under construction','Coming soon','Confirm availability')
    counts=Counter(h.get('availability') if h.get('availability') in groups else 'Confirm availability' for h in listings.values())
    fragments=['<span>Listings in the published inventory:</span> <strong>'+str(len(listings))+'</strong>']
    fragments.extend('<span>'+label+':</span> <strong>'+str(counts[label])+'</strong>' for label in groups if counts[label])
    result='<div data-city-inventory-answer="true"><p class="sub">'+' · '.join(fragments)+'</p>'
    nextgen=verified_nextgen_plans(listings.values())
    if nextgen:
        result+='<p class="sub"><span>Next Gen® floor plans for multigenerational living:</span> <span data-seo-plan-examples="true">'+escape(', '.join(nextgen))+'</span></p>'
    return result+'<p class="sub">Availability and construction status can change. Confirm the specific home before making plans.</p></div>'


# Verified municipal groupings, not parcel-level jurisdiction. New unknown city
# routes remain in the primary directory until their geography is reviewed.
COUNTY_CITY_GUIDES = (
    ('Lake County', ('groveland','clermont','minneola','eustis'), 'https://www.lakecountyfl.gov/296/Purchasing-Bids'),
    ('Polk County', ('davenport','haines-city','dundee','eagle-lake','lake-wales','winter-haven'), 'https://gis.polk-county.net/hosting/rest/services/All-In-One_Viewer/Roads_Map/MapServer/42'),
    ('Osceola County', ('kissimmee','st-cloud'), 'https://www.osceola.org/Community/About-Osceola-County/Cities-and-Communities'),
    ('Volusia County', ('edgewater',), 'https://www.volusia.org/services/emergency-services/emergency-management/pin/city-information.stml'),
)

def regional_city_guide(cities, valid_routes):
    from html import escape
    groups=[]
    for county, slugs, source in COUNTY_CITY_GUIDES:
        links=[]
        for slug in slugs:
            route='/areas/'+slug+'.html'
            if slug in cities and route in valid_routes:
                links.append('<a href="'+route+'">'+escape(cities[slug])+'</a>')
        if links:
            groups.append('<p class="sub"><strong>'+escape(county)+'</strong>: '+', '.join(links)+' · <a href="'+escape(source,quote=True)+'" target="_blank" rel="noopener noreferrer">County information</a></p>')
    if not groups:return ''
    return ('<section class="section local-search" id="regional-city-guide"><div class="wrap">'
            '<h2>Explore Central Florida new homes by county area</h2>'
            '<p class="sub">'+"Compare city guides and current Lennar home listings across Central Florida. These groups describe city areas, not the legal county of each property. Confirm the location and ownership costs of the specific homesite with Justin McCoy."+'</p>'+''.join(groups)+'</div></section>')
