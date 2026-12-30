"""Optional foreground daily updater for a persistent machine. No broker API."""
import time,subprocess,sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
base=Path(__file__).resolve().parent
while not (base/'HALT').exists():
    now=datetime.now(ZoneInfo('Asia/Kolkata'))
    marker=base/('checked-'+str(now.date()))
    if now.hour>=19 and not marker.exists():
        with (base/'daily.log').open('a') as log:
            print(now,flush=True,file=log)
            status=subprocess.run([sys.executable,'refresh.py'],cwd=base,stdout=log,stderr=log)
        if status.returncode:raise SystemExit('Check daily.log')
        marker.touch()
    time.sleep(60)
