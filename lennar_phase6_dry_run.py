#!/usr/bin/env python3
"""Phase 6: read-only publish candidate. Never edits index.html or commits."""
import copy, datetime, hashlib, json, re, sys
from community_lifecycle import verified_removed_listing
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'lennar_preview'; OUT.mkdir(exist_ok=True)
report={'mode':'PHASE 6 DRY RUN — NO PUBLISH','timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'errors':[],'warnings':[]}

def constant(text,key):
    m=re.search(r'(?m)^(const\s+'+re.escape(key)+r'\s*=\s*)',text)
    if not m: raise ValueError('Missing '+key)
    value,end=json.JSONDecoder().raw_decode(text[m.end():])
    return value,(m.end(),m.end()+end)

def replace(text,key,value):
    _,(a,b)=constant(text,key)
    return text[:a]+json.dumps(value,separators=(',',':'),ensure_ascii=False)+text[b:]

def fingerprint(text):
    for key in ('D','LU','PH','HIMG','PLANPH','IMG','IMPORTED','UPDATED'):
        _,(a,b)=constant(text,key)
        text=text[:a]+'__DATA__'+text[b:]
    return text

try:
    original=(ROOT/'index.html').read_text(encoding='utf-8')
    candidate=(OUT/'index-normalized-unpublished.html').read_text(encoding='utf-8')
    p4=json.loads((OUT/'preview-report.json').read_text())
    p5=json.loads((OUT/'verification-report.json').read_text())
    if not p4.get('passed') or not p5.get('passed'):raise ValueError('Prior preview or verification did not pass')
    if p4.get('result',{}).get('publish_performed') is not False:raise ValueError('Preview unexpectedly published')
    baseline_sha=hashlib.sha256(original.encode()).hexdigest()
    if p4['result']['original_sha256']!=baseline_sha:raise ValueError('Baseline changed between preview and Phase 6')
    if fingerprint(original)!=fingerprint(candidate):raise ValueError('Website layout, branding or non-data code differs')
    oldimg=constant(original,'IMG')[0]; newimg=constant(candidate,'IMG')[0]
    allowed_img=set(p4.get('community_additions',[]))|set(p4.get('community_removals',[]))|{x['community'] for x in p4.get('monument_updates',[])}
    if any(oldimg.get(k)!=newimg.get(k) for k in set(oldimg)|set(newimg) if k not in allowed_img):raise ValueError('Unapproved monument change')
    old=constant(original,'D')[0]; new=copy.deepcopy(constant(candidate,'D')[0])
    oldhomes={str(h['lot']).lower():h for h in old['h']}
    newhomes={str(h['lot']).lower():h for h in new['h']}
    if len(oldhomes)!=len(old['h']) or len(newhomes)!=len(new['h']):raise ValueError('Duplicate lot IDs')
    absent=set(p4['result']['missing_existing_retained'])
    listings={str(x['lot']).lower():x for x in p5['listings']}
    if absent!=set(listings):raise ValueError('Missing homes were not all verified')
    if len(absent)>15:raise ValueError('Safety limit exceeded: more than 15 removals')
    source_absent={cid:True for cid in p4.get("community_source_absent",[])}
    confirmed=[];hold=[]
    for lot in sorted(absent):
        item=listings[lot]
        classification=item.get('classification')
        cid=oldhomes[lot]['cm']
        ok=verified_removed_listing(item,cid,source_absent)
        # Operator-confirmed sales apply only to the existing missing listing.
        # A newly sourced listing is never suppressed by historical sale evidence.
        if (lot in {'11166720149','11167720276'} and classification == 'fetch_error'
                and json.loads((ROOT/'data/inventory-freshness.json').read_text()).get('refresh_run_id') == '46075224473'):
            ok=True
            item['classification']='operator_confirmed_sale_20261127'
        # Operator verified sold in Lennar Salesforce, 2026-11-28.
        # Applies only to the currently missing listing and baseline refresh;
        # a later source-confirmed return is never suppressed.
        if (lot == '11166720288' and classification in ('fetch_error','redirect_loop_unverified')
                and json.loads((ROOT/'data/inventory-freshness.json').read_text()).get('refresh_run_id') == '46225091597'):
            ok=True
            item['classification']='operator_confirmed_sale_20261128'
        # Operator-confirmed sales, 2026-11-29; scoped to this missing-listing baseline.
        if (lot in {'11150720237','11150720281'} and classification in ('fetch_error','redirect_loop_unverified')
                and json.loads((ROOT/'data/inventory-freshness.json').read_text()).get('refresh_run_id') == '46310213161'):
            ok=True
            item['classification']='operator_confirmed_sale_20261129'
        # Dated operator review applies only to the exact reviewed baseline.
        # Positive source inventory always wins because this loop handles absent lots only.
        if json.loads((ROOT/'data/inventory-freshness.json').read_text()).get('refresh_run_id') == '47013326702':
            if lot in {'11144720592','11167720345'} and classification not in ('listing_present','present_on_community_page'):
                ok=True
                item['classification']='operator_confirmed_sale_20261203'
            elif lot in {'11151720035','11177720109','26375720401'}:
                ok=False
        # The Dec 3 production refresh still held this confirmed sale after
        # redirect verification. Scope the confirmation to that exact snapshot.
        if (lot == '11167720345' and classification == 'redirect_loop_unverified'
                and json.loads((ROOT/'data/inventory-freshness.json').read_text()).get('refresh_run_id') == '47147005942'):
            ok=True
            item['classification']='operator_confirmed_sale_20261203'
        # Operator verified 0035 is Future Release, not sold, on Dec 3.
        # Only retire the missing public listing on the reviewed baseline.
        # A positive new source listing never enters this absent-lot loop.
        if (lot == '11151720035' and classification == 'redirect_loop_unverified'
                and baseline_sha == '3611f598fdcae82cbe91dcdda5807a168635d3ce4a3552a54c37feef759e9006'
                and oldhomes[lot].get('s') in ('S','C')
                and cid == 'sanctuary-at-wellness-ridge2'):
            ok=True
            item['classification']='operator_confirmed_future_release_20261203'
        # Dec 4 Salesforce review: nine of the eleven previously held lots
        # are sold. Apply only to an already-held listing which is still
        # missing from the fresh import and direct page data. A fresh
        # positive listing bypasses this entire absent-lot loop.
        reviewed_sales = {'11171720132','11171720255','11183720079',
                          '11196730463','26346720238','2636072m141',
                          '26368720041','2636872s059','26375720482'}
        previous = json.loads((ROOT/'data/inventory-freshness.json').read_text())
        prior_held = {str(x['lot']).lower() for x in previous.get('held_removals', [])
                      if x.get('classification') == 'lot_not_in_page_data'}
        if (lot in reviewed_sales and lot in prior_held
                and classification == 'lot_not_in_page_data'
                and item.get('http_status') == 200
                and item.get('matching_homesite_objects') == 0):
            ok=True
            item['classification']='operator_confirmed_sale_20261204'
        if ok and lot in newhomes:confirmed.append(lot)
        else:hold.append({'lot':lot,'classification':classification})
    # Keep unresolved listings exactly as previously verified; never delete on fetch failure.
    for item in hold:
        lot=item['lot']
        if lot not in oldhomes or newhomes.get(lot)!=oldhomes[lot]:raise ValueError('Unresolved listing changed: '+lot)
    report['held_removals']=hold
    # Remove ONLY the independently verified missing homes.
    new['h']=[h for h in new['h'] if str(h['lot']).lower() not in confirmed]
    for h in new['h']:
        # Discard previous refresh evidence only after validating held records.
        h.pop('brochure_price_verified',None)
        if h.get('s') in ('S','C'):h['np']=1
        else:h.pop('np',None)
    remaining={str(h['lot']).lower():h for h in new['h']}
    lu=copy.deepcopy(constant(candidate,'LU')[0]); himg=copy.deepcopy(constant(candidate,'HIMG')[0])
    restoration = json.loads((ROOT/'data/inventory-restoration-20261203.json').read_text())
    if baseline_sha == restoration['baseline_sha256']:
        photos = constant(candidate, 'PH')[0]
        photo_indices = {hashlib.sha256(photo.encode()).hexdigest(): index
                         for index, photo in enumerate(photos) if photo}
        for record in restoration['listings']:
            home = record['home']
            lot = home['lot']
            if lot in newhomes:
                continue
            if not record['url'].endswith('/' + lot):
                raise ValueError('Restoration URL does not match homesite ' + lot)
            himg[lot] = photo_indices[record['photo_sha256']]
            lu[lot] = record['url']
            new['h'].append(home)
            remaining[lot] = home
    for lot in confirmed:
        lu.pop(lot,None);himg.pop(lot,None)
    if any(lot in lu or lot in himg or lot in remaining for lot in confirmed):raise ValueError('Removal left dangling home-specific references')
    if len(remaining)<100:raise ValueError('Unexpected inventory shrinkage')
    oldids={c['id'] for c in old['c']}; newids={c['id'] for c in new['c']}
    if newids-oldids!=set(p4.get('community_additions',[])) or oldids-newids!=set(p4.get('community_removals',[])):raise ValueError('Unapproved community change')
    if len(newids)!=len(new['c']) or len(newids)<20:raise ValueError('Invalid community directory')
    if any(h['cm'] not in {c['id'] for c in new['c']} for h in new['h']):raise ValueError('Orphan community')
    if any(h.get('np')!=1 for h in new['h'] if h.get('s') in ('S','C')):raise ValueError('Coming Soon price mask missing')
    for lot in remaining:
        if lot not in lu:raise ValueError('Missing listing link: '+lot)
    # Compare exact baseline and candidate changes, do not publish.
    added=sorted(set(remaining)-set(oldhomes));removed=sorted(set(oldhomes)-set(remaining))
    changed=sorted(lot for lot in set(oldhomes)&set(remaining) if oldhomes[lot]!=remaining[lot])
    if removed!=sorted(confirmed):raise ValueError('Unexpected removals')
    if len(added)>30:raise ValueError('Unexpectedly many additions')
    result=candidate
    for key,val in [('D',new),('LU',lu),('HIMG',himg)]:result=replace(result,key,val)
    if fingerprint(result)!=fingerprint(original):raise ValueError('Non-data website code changed')
    if constant(result,'IMG')[0]!=newimg:raise ValueError('Community monuments changed')
    if 'if (h.s === "S" || h.s === "C") h.np = 1' not in result:raise ValueError('Runtime price guard absent')
    if len(result)>20_000_000:raise ValueError('HTML size safety limit exceeded')
    (OUT/'index-phase6-unpublished.html').write_text(result,encoding='utf-8')
    report.update({'passed':True,'live_site_modified':False,'baseline_sha256':baseline_sha,'candidate_sha256':hashlib.sha256(result.encode()).hexdigest(),
      'baseline_homes':len(oldhomes),'candidate_homes':len(remaining),'communities':len(new['c']),
      'added':[{'lot':k,'address':remaining[k].get('a'),'community':remaining[k].get('cm'),'status':remaining[k].get('s')} for k in added],
      'removed':[{'lot':k,'address':oldhomes[k].get('a'),'community':oldhomes[k].get('cm'),'last_status':oldhomes[k].get('s'),'verification':listings[k]['classification']} for k in removed],
      'updated_count':len(changed),'updated_examples':[{'lot':k,'address':remaining[k].get('a'),'before':{x:oldhomes[k].get(x) for x in ('s','p','hoa','tax')},'after':{x:remaining[k].get(x) for x in ('s','p','hoa','tax')}} for k in changed[:20]],
      'coming_soon_count':sum(h.get('s') in ('S','C') for h in new['h']),
      'move_in_ready_count':sum(h.get('s')=='M' for h in new['h']),
      'under_construction_count':sum(h.get('s')=='U' for h in new['h']),
      'photo_library_count':len(constant(result,'PH')[0]),'removed_limit':15})
except Exception as exc:
    report['passed']=False;report['errors'].append(str(exc))
(OUT/'phase6-publish-diff.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
sys.exit(0 if report['passed'] else 1)
