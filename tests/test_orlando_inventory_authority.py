import unittest
from orlando_inventory_authority import reconcile,assert_parity,authority_rows,metadata_is_active

A,B,C="11111111111","22222222222","33333333333"
def row(lot,price=300000,status="MOVE_IN_READY"):
    return dict(lot=lot,url="/new-homes/florida/orlando/city/community/plan/"+lot,status=status,price=price,wasPrice=price+10000)
def snapshot(*rows):
    return dict(complete=True,scope="ORL",total=len(rows),rows=list(rows))
def home(lot,p=400000):
    return dict(lot=lot,p=p,s="M",w=p,brochure_price_verified=p)
class RegionalAuthorityTest(unittest.TestCase):
    def test_exact_set_price_status_and_coming_soon(self):
        s=snapshot(row(A,315000,"COMING_SOON"),row(B,325000,"UNDER_CONSTRUCTION"))
        result=reconcile({"h":[home(A),home(B),home(C)]},s)
        self.assertEqual([x["lot"] for x in result["h"]],[A,B])
        self.assertEqual(result["h"][0]["regional_price_verified"],315000)
        self.assertNotIn("brochure_price_verified",result["h"][0])
        self.assertEqual(result["h"][0]["w"],315000)
        self.assertEqual(result["h"][1]["s"],"U")
        assert_parity(result,s)
    def test_returning_home_current_price(self):
        s=snapshot(row(A),row(C,289000))
        result=reconcile({"h":[home(A),home(C)]},s)
        self.assertEqual(result["h"][1]["p"],289000)
    def test_missing_metadata_never_silently_drops_source_home(self):
        with self.assertRaises(ValueError):reconcile({"h":[home(A)]},snapshot(row(A),row(B)))
    def test_incomplete_duplicate_wrong_market_and_price_rejected(self):
        for s in ({**snapshot(row(A)),"complete":False},{**snapshot(row(A)),"total":2},
                  snapshot(row(A),row(A)),snapshot({**row(A),"url":"/new-homes/florida/space-coast-melbourne/city/community/plan/"+A}),
                  snapshot(row(A,0))):
            with self.assertRaises(ValueError):authority_rows(s)
    def test_same_count_wrong_identity_and_wrong_price_rejected(self):
        s=snapshot(row(A))
        with self.assertRaises(ValueError):assert_parity({"h":[home(B)]},s)
        with self.assertRaises(ValueError):assert_parity({"h":[home(A)]},s)
    def test_formatted_public_price_takes_precedence(self):
        s=snapshot({**row(A,453490,"COMING_SOON"),"formattedPrice":"$448,490"})
        result=reconcile({"h":[home(A)]},s)
        self.assertEqual(result["h"][0]["p"],448490)
        assert_parity(result,s)
    def test_non_numeric_public_price_fails_closed(self):
        s=snapshot({**row(A),"formattedPrice":"Contact us"})
        with self.assertRaises(ValueError):authority_rows(s)
    def test_secondary_metadata_cannot_override_terminal_status(self):
        for status in ("MOVE_IN_READY","UNDER_CONSTRUCTION","COMING_SOON"):
            self.assertTrue(metadata_is_active({"status":status}))
        for status in ("SOLD","PENDING","UNDER_CONTRACT",None):
            self.assertFalse(metadata_is_active({"status":status}))

    def test_transition_rechecks_full_snapshot_before_removing_or_restoring(self):
        import json,tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        import build_inventory_with_recheck as retry
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            report=root/"report.json"; preview=root/"preview.html"; source=root/"snapshot.json"
            calls=[]
            def run(args,**kwargs):
                calls.append(args[-1])
                if args[-1]=="audit_orlando_public_pagination.py":
                    source.write_text(json.dumps(snapshot(row(A))))
                    return SimpleNamespace(returncode=0)
                if len(calls)==1:
                    report.write_text(json.dumps({"passed":False,"retryable_inventory_transition":{"lot":B}}))
                    return SimpleNamespace(returncode=1)
                self.assertEqual(kwargs["env"]["LENNAR_METADATA_RECHECK"],"1")
                self.assertNotIn(B,authority_rows(json.loads(source.read_text())))
                preview.write_text("verified"); report.write_text('{"passed":true}')
                return SimpleNamespace(returncode=0)
            with patch.multiple(retry,REPORT=report,PREVIEW=preview,SNAPSHOT=source):
                retry.build_with_recheck(run=run,sleep=lambda _:None)
            self.assertEqual(calls,["build_lennar_preview.py","audit_orlando_public_pagination.py","build_lennar_preview.py"])
            restored=reconcile({"h":[home(A),home(B)]},snapshot(row(A),row(B,315000)))
            self.assertEqual(restored["h"][1]["p"],315000)

    def test_non_transition_build_error_never_retries_or_publishes(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        import build_inventory_with_recheck as retry
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); calls=[]
            def run(args,**kwargs):
                calls.append(args[-1])
                (root/"report.json").write_text('{"passed":false}')
                return SimpleNamespace(returncode=1)
            with patch.multiple(retry,REPORT=root/"report.json",PREVIEW=root/"preview.html",SNAPSHOT=root/"snapshot.json"):
                with self.assertRaises(RuntimeError):
                    retry.build_with_recheck(run=run,sleep=lambda _:None)
            self.assertEqual(calls,["build_lennar_preview.py"])

if __name__=="__main__":unittest.main()
