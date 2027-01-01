"""Collect a new complete as-observed vintage in an unused private directory."""
import sys,time
from urllib.request import urlopen
from pathlib import Path
import pandas as pd
from .store import sources, BASE

if __name__=='__main__':
    root,calendar=map(Path,sys.argv[1:])
    root.mkdir(exist_ok=False)
    for name,url in sources(pd.to_datetime(calendar.read_text().splitlines())):
        with urlopen(BASE+url,timeout=45) as r:
            content=r.read()
        if not content or content.lstrip().startswith(b'<'):
            raise ValueError(name)
        (root/name).write_bytes(content)
        time.sleep(.6)
