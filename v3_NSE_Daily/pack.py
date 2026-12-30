from pathlib import Path
import hashlib,json,zipfile
def dig(f):
    with f.open('rb') as x:return hashlib.file_digest(x,'sha256').hexdigest()
files=sorted(Path('months').glob('*.parquet'))
manifest={};n=0;size=10**9
for p in files:
    if size+p.stat().st_size>94000000:
        n+=1;size=0
        target='NSE-months-%02d.zip'%n
        with zipfile.ZipFile(target,'w'):pass
    with zipfile.ZipFile(target,'a') as z:z.write(p)
    size+=p.stat().st_size
    manifest[str(p)]={'sha256':dig(p),'bytes':p.stat().st_size,'bundle':target}
Path('inventory.json').write_text(json.dumps(manifest,indent=2))
print(len(files),sum(a['bytes'] for a in manifest.values()),n)
