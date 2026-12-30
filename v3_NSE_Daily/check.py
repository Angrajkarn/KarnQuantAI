from pathlib import Path
import json,hashlib,zipfile
def restore(drive):
    inv=json.load(open('inventory.json'))
    Path('months').mkdir(exist_ok=True)
    for name,item in inv.items():
        p=Path(name)
        if not p.exists():
            with zipfile.ZipFile(drive/item['bundle']) as z:buf=z.read(name)
            if hashlib.sha256(buf).hexdigest()!=item['sha256']:raise ValueError(name)
            p.write_bytes(buf)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:raise ValueError(name)
    print(len(inv),'matched')
if __name__=='__main__':
    import sys
    restore(Path(sys.argv[1]))
