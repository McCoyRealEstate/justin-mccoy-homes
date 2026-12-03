"""Read-only probe of the official brochure directory; never authorizes removal."""
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
from audit_community_sources import read, BASE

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

if __name__ == "__main__":
    main()
