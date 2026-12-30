"""From an exported Drive folder, verify and reassemble exact Parquet files."""
from pathlib import Path
import hashlib,sys,json,shutil
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def restore(src):
    for name,m in json.load(open('manifest.json')).items():
        dst=Path(name) if name.startswith('Futures-') else Path('data')/name
        dst.parent.mkdir(exist_ok=True)
        if not dst.exists():
            tmp=dst.with_suffix('.partial')
            with tmp.open('wb') as f:
                for part,sha in (m['parts'] or {name:m['sha256']}).items():
                    p=src/part
                    if digest(p)!=sha:raise ValueError('Incorrect input '+part)
                    with p.open('rb') as r:shutil.copyfileobj(r,f)
            if digest(tmp)!=m['sha256']:raise ValueError(name)
            tmp.rename(dst)
        if digest(dst)!=m['sha256']:raise ValueError(name)
        print('Verified',name,flush=True)
if __name__=='__main__':restore(Path(sys.argv[1]))
