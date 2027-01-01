import hashlib
import unittest
from datetime import datetime, timezone, timedelta
from verified_metadata_recovery import recover_verified_home
from orlando_inventory_authority import reconcile, assert_parity

LOT="11111111111"
PATH="/new-homes/florida/orlando/city/community/collection/plan/"+LOT
NOW=datetime(2026,12,12,tzinfo=timezone.utc)
SHA=hashlib.sha256(b"verified").hexdigest()
ROW=dict(lot=LOT,url=PATH,address="123 Main Street",status="UNDER_CONSTRUCTION",price=350000,formattedPrice="$345,000",wasPrice=360000)
OLD=dict(lot=LOT,cm="community",collection_url=PATH.rsplit("/",2)[0],a="123 MAIN STREET",pl="Plan",bd=4,ba=3,sq=2000,s="M",p=400000,w=420000)
FRESH=dict(verification_status="complete",source_sha256=SHA,verified_at=(NOW-timedelta(hours=2)).isoformat())

class RecoveryTest(unittest.TestCase):
    def recover(self,row=ROW,old=OLD,link=PATH,fresh=FRESH,sha=SHA):
        return recover_verified_home(LOT,row,old,link,fresh,sha,NOW)

    def test_exact_prior_home_current_price_and_status(self):
        home,stamp=self.recover(link=PATH.split("/orlando/")[1])
        self.assertEqual((home["p"],home["s"],home["w"]),(345000,"U",360000))
        self.assertEqual(home["sq"],2000)
        self.assertEqual(OLD["p"],400000)
        self.assertEqual(stamp,FRESH["verified_at"])
        snapshot=dict(complete=True,scope="ORL",total=1,rows=[ROW])
        assert_parity(reconcile({"h":[home]},snapshot),snapshot)

    def test_reject_unverified_baseline_and_identity_conflicts(self):
        self.assertIsNone(self.recover(old=None))
        self.assertIsNone(self.recover(sha="changed"))
        self.assertIsNone(self.recover(fresh={**FRESH,"verification_status":"partial"}))
        self.assertIsNone(self.recover(link=PATH.replace("/plan/","/other/")))
        self.assertIsNone(self.recover(old={**OLD,"cm":"other"}))
        self.assertIsNone(self.recover(old={**OLD,"collection_url":"/other"}))
        self.assertIsNone(self.recover(row={**ROW,"address":"124 Main Street"}))
        self.assertIsNone(self.recover(row={**ROW,"address":"TBD"}))
        self.assertIsNone(self.recover(row={**ROW,"status":"SOLD"}))
        self.assertIsNone(self.recover(row={**ROW,"formattedPrice":"Call"}))
        self.assertIsNone(self.recover(link="https://not-lennar.example"+PATH))

    def test_reuse_age_never_resets(self):
        original=(NOW-timedelta(days=6)).isoformat()
        _,stamp=self.recover(fresh={**FRESH,"metadata_reuse":{LOT:original}})
        self.assertEqual(stamp,original)
        self.assertIsNone(self.recover(fresh={**FRESH,"metadata_reuse":{LOT:(NOW-timedelta(days=8)).isoformat()}}))

    def test_coming_soon_uses_current_authority(self):
        home,_=self.recover(row={**ROW,"status":"COMING_SOON"})
        self.assertEqual((home["s"],home["p"],home["np"]),("S",345000,1))
        self.assertNotIn("regional_price_verified",home)
