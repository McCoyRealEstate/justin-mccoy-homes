"""Retry a read-only candidate when a homesite is changing source status."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPORT=Path("lennar_preview/preview-report.json")
PREVIEW=Path("lennar_preview/index-preview.html")
SNAPSHOT=Path("orlando-authority-snapshot.json")

def build_with_recheck(run=subprocess.run, sleep=time.sleep):
    delays=(15,30,60,120)
    for attempt in range(len(delays)+1):
        REPORT.unlink(missing_ok=True)
        PREVIEW.unlink(missing_ok=True)
        env={**os.environ,"LENNAR_METADATA_RECHECK":"1" if attempt else "0"}
        result=run([sys.executable,"build_lennar_preview.py"],env=env)
        if result.returncode==0:
            if not PREVIEW.is_file() or json.loads(REPORT.read_text()).get("passed") is not True:
                raise RuntimeError("Candidate missing or unverified")
            return
        try:
            transition=json.loads(REPORT.read_text()).get("retryable_inventory_transition")
        except (OSError,ValueError,TypeError):
            transition=None
        if not transition or attempt==len(delays):
            raise RuntimeError("Candidate build failed; refusing publication")
        print("Recheck complete regional snapshot before retrying metadata: "+json.dumps(transition),flush=True)
        SNAPSHOT.unlink(missing_ok=True)
        sleep(delays[attempt])
        run([sys.executable,"audit_orlando_public_pagination.py"],check=True)
        if not SNAPSHOT.is_file():
            raise RuntimeError("Fresh regional snapshot missing")
        from orlando_inventory_authority import authority_rows
        source=authority_rows(json.loads(SNAPSHOT.read_text()))
        print("Transition homesite "+str(transition["lot"])+" still in regional inventory: "+str(transition["lot"] in source),flush=True)

if __name__=="__main__":
    build_with_recheck()
