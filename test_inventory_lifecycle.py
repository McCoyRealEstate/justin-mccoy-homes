"""Offline regression of actual phase-6 candidate reconciliation."""
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
SCRIPT=Path(__file__).with_name('lennar_phase6_dry_run.py')
LOT='11166720149'
def home(lot,price=400000):
    return dict(lot=lot,cm='c0',s='M',p=price,a='Test address')
def html(homes):
    vals=dict(D=dict(h=homes,c=[dict(id='c'+str(i)) for i in range(20)]),LU={h['lot']:h['lot'] for h in homes},PH=['fixture-photo'],HIMG={},PLANPH={},IMG={},IMPORTED='',UPDATED='')
    return '\n'.join('const '+k+' = '+json.dumps(v)+';' for k,v in vals.items())+'\nif (h.s === "S" || h.s === "C") h.np = 1'
def run(old,new,missing,classification,runid,restoration=None,prior_held=()):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp); out=p/'lennar_preview';out.mkdir();(p/'data').mkdir()
        shutil.copy(SCRIPT,p/SCRIPT.name)
        shutil.copy(SCRIPT.with_name('community_lifecycle.py'),p/'community_lifecycle.py')
        baseline=html(old)
        baseline_hash = hashlib.sha256(baseline.encode()).hexdigest()
        fixture = dict(baseline_sha256=baseline_hash if restoration else 'different-baseline',
                       listings=restoration or [])
        (p/'data/inventory-restoration-20261203.json').write_text(json.dumps(fixture))
        (p/'index.html').write_text(baseline)
        (out/'index-normalized-unpublished.html').write_text(html(new))
        (p/'data/inventory-freshness.json').write_text(json.dumps(dict(refresh_run_id=runid,held_removals=[dict(lot=k,classification='lot_not_in_page_data') for k in prior_held])))
        (out/'preview-report.json').write_text(json.dumps(dict(passed=True,result=dict(publish_performed=False,original_sha256=hashlib.sha256(baseline.encode()).hexdigest(),missing_existing_retained=missing))))
        listings = [
            dict(lot=k, classification=classification, http_status=200,
                 redirected=True, matching_homesite_objects=0, final_path_matches_lot=False)
            for k in missing
        ]
        if classification == 'listing_explicitly_sold':
            for listing in listings:
                listing.update(redirected=False, matching_homesite_objects=1,
                               final_path_matches_lot=True, statuses=['SOLD'])
        (out/'verification-report.json').write_text(json.dumps(dict(passed=True, listings=listings)))
        subprocess.run([sys.executable,str(p/SCRIPT.name)],check=True,capture_output=True,text=True)
        assert (p/'index.html').read_text()==baseline
        report=json.loads((out/'phase6-publish-diff.json').read_text())
        result=json.JSONDecoder().raw_decode((out/'index-phase6-unpublished.html').read_text().split('const D = ',1)[1])[0]['h']
        return report,result
base=[home('fixture'+str(i)) for i in range(101)]
old=base+[home(LOT)]
r,sold=run(old,old,[LOT],'fetch_error','46075224473')
assert len(sold)==101 and r['removed'][0]['lot']==LOT
print('PASS operator confirmed sale')
returned=sold+[dict(home(LOT,425000),a='Updated address')]
r,active=run(sold,returned,[],'','later')
assert r['added'][0]['lot']==LOT and active[-1]['p']==425000 and active[-1]['a']=='Updated address'
print('PASS returned candidate with fresh price and address')
r,held=run(active,active,[LOT],'fetch_error','later')
assert held==active and r['held_removals'][0]['lot']==LOT
print('PASS later source failure retains listing')
r,redirected=run(held,held,[LOT],'lot_not_in_page_data','later')
assert redirected==active and r['held_removals'][0]['lot']==LOT
print('PASS floor plan redirect retains the listing in an active community')
r,resold=run(redirected,redirected,[LOT],'listing_explicitly_sold','later')
assert resold==base and r['removed'][0]['lot']==LOT
print('PASS verified resale after recovery')
r,again=run(resold,resold+[home(LOT,410000)],[],'','later')
assert again[-1]['p']==410000 and len({h['lot'] for h in again})==len(again)
print('PASS second return without duplicates')

waterlin = '11167720345'
sanctuary = '11151720035'
confirmed_baseline = base + [home(waterlin), home(sanctuary)]
r, cleaned = run(confirmed_baseline, confirmed_baseline, [waterlin, sanctuary],
                 'redirect_loop_unverified', '47147005942')
assert [item['lot'] for item in r['removed']] == [waterlin]
assert [item['lot'] for item in r['held_removals']] == [sanctuary]
assert cleaned == base + [home(sanctuary)]
print('PASS current Waterlin sale removes only the operator-confirmed lot')

r, stale = run(confirmed_baseline, confirmed_baseline, [waterlin, sanctuary],
               'redirect_loop_unverified', 'later')
assert stale == confirmed_baseline and not r['removed']
print('PASS Waterlin confirmation cannot remove a lot from a later baseline')

updated_waterlin = home(waterlin, 425000)
r, returned_waterlin = run(confirmed_baseline, base + [updated_waterlin, home(sanctuary)],
                           [sanctuary], 'redirect_loop_unverified', '47147005942')
assert updated_waterlin in returned_waterlin and not r['removed']
print('PASS current source inventory takes precedence over the Waterlin sale confirmation')

restored = home('restored', 313290)
restoration = [dict(home=restored, url='community/plan/restored',
                    photo_sha256=hashlib.sha256(b'fixture-photo').hexdigest())]
r, restored_candidate = run(base, base, [], '', 'later', restoration)
assert restored_candidate[-1] == restored and r['added'][0]['lot'] == 'restored'
reappeared = home('restored', 315290)
r, current_candidate = run(base, base + [reappeared], [], '', 'later', restoration)
assert current_candidate[-1] == reappeared
r, later_candidate = run(base, base, [], '', 'later')
assert later_candidate == base and not r['added']
print('PASS restoration is scoped to the reviewed baseline and current source inventory takes precedence')

# Dec 4 operator review: nine sold, two still available in Salesforce.
reviewed_sales = ['11171720132','11171720255','11183720079','11196730463',
                  '26346720238','2636072m141','26368720041','2636872s059','26375720482']
reviewed_available = ['26375720401','11177720109']
disputed = reviewed_sales + reviewed_available
reviewed_baseline = base + [home(k) for k in disputed]
r, cleaned = run(reviewed_baseline, reviewed_baseline, disputed,
                 'lot_not_in_page_data','dec4',prior_held=disputed)
assert {x['lot'] for x in r['removed']} == set(reviewed_sales)
assert {x['lot'] for x in r['held_removals']} == set(reviewed_available)
assert {h['lot'] for h in cleaned} == {h['lot'] for h in base} | set(reviewed_available)
r, recovered = run(cleaned, cleaned+[home(reviewed_sales[0],415000)], [],
                   '', 'later',prior_held=reviewed_available)
assert recovered[-1]['p']==415000 and not r['removed']
r, unknown = run(reviewed_baseline, reviewed_baseline, disputed,
                 'fetch_error','dec4',prior_held=disputed)
assert unknown == reviewed_baseline and not r['removed']
r, unreviewed = run(reviewed_baseline, reviewed_baseline, disputed,
                    'lot_not_in_page_data','later')
assert unreviewed == reviewed_baseline and not r['removed']
print('PASS reviewed nine sales, two confirmed active, source return, outage and prior hold scope')
