from pathlib import Path
import hashlib,json,pyarrow.parquet as pq
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
out=Path('shards');out.mkdir(exist_ok=True)
def split(files):
    manifest={}
    for p in files:
        size=p.stat().st_size
        items={}
        if size>100000000:
            with p.open('rb') as src:
                i=0
                while block:=src.read(100000000):
                    part=out/f'{p.name}.{i:03}'
                    part.write_bytes(block)
                    items[part.name]=digest(part)
                    i+=1
        manifest[p.name]=dict(bytes=size,rows=pq.ParquetFile(p).metadata.num_rows,sha256=digest(p),parts=items)
    return manifest
if __name__=='__main__':
    files=sorted(Path('data').glob('*.parquet'))
    if Path('Futures-EOD.parquet').exists():files.append(Path('Futures-EOD.parquet'))
    Path('manifest.json').write_text(json.dumps(split(files),indent=2))
