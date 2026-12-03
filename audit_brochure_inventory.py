"""Read-only probe of the official brochure directory; never authorizes removal."""
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
from audit_community_sources import session, BASE
from bs4 import BeautifulSoup

def read(url):
    response = session.get(url, timeout=60)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    tag = soup.find('script', id='__NEXT_DATA__')
    payload = json.loads(tag.string) if tag and tag.string else {}
    props = payload.get('props', {}).get('pageProps', {})
    state = props.get('initialApolloState') or {}
    print(json.dumps({'url': url, 'final_url': response.url, 'title': soup.title.get_text(strip=True) if soup.title else None, 'page_props_keys': sorted(props), 'page_props_shapes': {k: sorted(v)[:50] if isinstance(v, dict) else type(v).__name__ for k,v in props.items()}, 'links': sorted({a['href'] for a in soup.find_all('a', href=True)})[:200], 'scripts': [s.get('src') for s in soup.find_all('script', src=True)]}, default=str))
    return state, soup

DIRECTORY = BASE + "/brochure"

def summarize(state, soup, url):
    links = sorted({urljoin(url, a["href"]) for a in soup.find_all("a", href=True)
                    if "brochure" in urlparse(urljoin(url, a["href"])).path.lower()
                    and urlparse(urljoin(url, a["href"])).hostname in {"www.lennar.com", "lennar.com"}})
    homes = [{"lot": v.get("lotid"), "status": v.get("status"), "price": v.get("price"),
              "url": v.get("url")} for v in state.values()
             if isinstance(v, dict) and v.get("__typename") == "HomesiteType"]
    return {"url": url, "brochure_links": links, "homes": homes,
            "root_query_keys": sorted(state.get("ROOT_QUERY", {}).keys()),
            "view_more_controls": sum("view more" in b.get_text(" ", strip=True).lower()
                                      for b in soup.find_all(["button", "a"])),
            "complete": False}

def main():
    state, soup = read(DIRECTORY)
    directory = summarize(state, soup, DIRECTORY)
    report = {"directory": directory, "pages": [], "authorizes_removal": False}
    for url in directory["brochure_links"]:
        if url.rstrip("/") == DIRECTORY.rstrip("/"):
            continue
        if not urlparse(url).path.startswith("/new-homes/florida/orlando/"):
            continue
        try:
            state, soup = read(url)
            report["pages"].append(summarize(state, soup, url))
        except Exception as exc:
            report["pages"].append({"url": url, "error": str(exc), "complete": False})
    Path("brochure-source-audit.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    if not report["pages"]:
        raise RuntimeError("No community brochure pages discovered; browser discovery required")

if __name__ == "__main__":
    main()
