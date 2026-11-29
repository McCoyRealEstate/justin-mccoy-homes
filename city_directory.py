"""Canonical city labels and SEO route slugs used by every city navigation."""
import re

PREFERRED_CITIES = (
    "Groveland", "Clermont", "Minneola", "St. Cloud",
    "Davenport", "Haines City", "Kissimmee", "Eustis",
)


def city_slug(value):
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return "st-cloud" if slug in ("saint-cloud", "st-cloud") else slug


def city_label(value):
    value = str(value or "").strip()
    return "St. Cloud" if city_slug(value) == "st-cloud" else value


def city_routes(communities):
    """Only publish cities grounded in the verified active community directory."""
    discovered = {}
    for community in communities:
        label = city_label(community.get("city", ""))
        slug = city_slug(label)
        if label and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            discovered.setdefault(slug, label)
    order = {city_slug(name): n for n, name in enumerate(PREFERRED_CITIES)}
    return dict(sorted(discovered.items(), key=lambda pair: (order.get(pair[0], len(order)), pair[1].casefold())))
