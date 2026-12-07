"""Read-only AI search discovery diagnostics. No model-training policy changes."""
import re,json,sys
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ORIGIN='https://jus3d.com'
SEARCH_AGENTS=('OAI-SearchBot','Googlebot','bingbot','PerplexityBot','Claude-SearchBot')
RESTRICTED=re.compile(r'\b(?:noindex|none|nosnippet|max-snippet\s*:\s*0)\b',re.I)

def policy(robots,urls):
    # urllib.robotparser is suitable for our simple literal-path policy.
    # Treat more complex future rules as requiring review, not a false pass.
    rules=[line.split('#',1)[0].strip() for line in robots.splitlines()]
    complex_rules=any(re.match(r'^(?:allow|disallow)\s*:',line,re.I) and any(c in line.split(':',1)[1] for c in '*$') for line in rules)
    parser=RobotFileParser()
    parser.parse(robots.splitlines())
    return {'requires_manual_review':complex_rules,'agents':{agent:{'allowed':sum(parser.can_fetch(agent,url) for url in urls),'total':len(urls),'blocked':[url for url in urls if not parser.can_fetch(agent,url)]} for agent in SEARCH_AGENTS},'sitemap_declared':ORIGIN+'/sitemap.xml' in (parser.site_maps() or [])}

def inspect_response(url,status,html,headers,agent):
    soup=BeautifulSoup(html,'html.parser')
    head=soup.head
    flags=[]
    if status!=200:flags.append('HTTP '+str(status))
    if not head:flags.append('Missing document head')
    else:
        if [x.get('href') for x in head.select('link[rel="canonical"]')]!=[url]:flags.append('Canonical mismatch')
        for tag in head.find_all('meta',attrs={'name':True}):
            name=tag['name'].casefold()
            if name in ('robots',agent.casefold()) and RESTRICTED.search(tag.get('content','')):
                flags.append('Possible search/snippet restriction: '+name)
    for key,value in headers.items():
        if key.casefold()=='x-robots-tag' and RESTRICTED.search(value):
            flags.append('Review X-Robots-Tag: '+value)
    if not soup.h1 or not soup.h1.get_text(strip=True):flags.append('No static primary heading')
    return {'url':url,'agent':agent,'http_status':status,'flags':flags}

def main(output):
    def get(url,agent=None):
        return requests.get(url,headers={'User-Agent':agent or 'Jus3D-AI-Readiness-Audit'},timeout=20,allow_redirects=False)
    robots=get(ORIGIN+'/robots.txt')
    sitemap=get(ORIGIN+'/sitemap.xml')
    robots.raise_for_status();sitemap.raise_for_status()
    assert robots.status_code==sitemap.status_code==200
    urls=[e.text for e in ET.fromstring(sitemap.content).findall('.//{*}loc')]
    assert urls and len(set(urls))==len(urls)
    assert all(urlsplit(url).scheme=='https' and urlsplit(url).netloc=='jus3d.com' and not urlsplit(url).query and not urlsplit(url).fragment for url in urls)
    result={'method':'Robots policy evaluation and simulated user-agent HTTP checks; not verified crawler visits, index inclusion, or AI citation counts.','robots':policy(robots.text,urls),'sample_probes':[]}
    sample=[ORIGIN+'/',ORIGIN+'/about/',ORIGIN+'/communities/meadow-pointe.html',ORIGIN+'/areas/st-cloud.html']
    for url in sample:
        if url not in urls:continue
        for agent in SEARCH_AGENTS:
            try:
                response=get(url,agent)
                result['sample_probes'].append(inspect_response(url,response.status_code,response.text,response.headers,agent))
            except requests.RequestException as exc:
                result['sample_probes'].append({'url':url,'agent':agent,'flags':[str(exc)]})
    result['flagged_probes']=sum(bool(x['flags']) for x in result['sample_probes'])
    Path(output).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    # A read-only diagnostic, separate from the production publication gate.
    if result['flagged_probes'] or result['robots']['requires_manual_review'] or not result['robots']['sitemap_declared'] or any(x['blocked'] for x in result['robots']['agents'].values()):
        raise SystemExit('AI search discovery diagnostics require review')

if __name__=='__main__':main(sys.argv[1])
