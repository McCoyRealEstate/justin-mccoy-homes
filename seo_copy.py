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

def city_description(slug, city):
    return CITY_DESCRIPTIONS.get(slug, 'Explore Lennar new homes in '+city+', FL. Compare communities, floor plans and listings with Justin McCoy.')

def community_description(slug, name, city, inactive=False):
    if inactive:
        return 'Interested in '+name+' in '+city+', FL? Explore nearby Lennar communities or contact Justin McCoy about future availability.'
    return COMMUNITY_DESCRIPTIONS.get(slug, 'Explore Lennar new homes at '+name+' in '+city+', FL. Review floor plans and property details with Justin McCoy.')
