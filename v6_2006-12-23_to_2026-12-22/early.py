import json,zipfile,io,hashlib,pandas as pd,os
with zipfile.ZipFile('early.zip','w') as dst:
 for meta in json.load(open('files.json'))['downloads'][2:]:
  f=meta['filename']
  assert os.stat(f).st_size==meta['fileSize'] and hashlib.sha1(open(f,'rb').read()).hexdigest()==meta['sha1Checksum']
  z=zipfile.ZipFile(f)
  for name in z.namelist():
   if not '2006-12-23'<=name[:10]<'2010-01-01':continue
   q=zipfile.ZipFile(io.BytesIO(z.read(name)))
   assert len(q.namelist())==1
   n=q.namelist()[0]
   assert pd.to_datetime(n[2:11],format='%d%b%Y')==pd.Timestamp(name[:10])
   dst.writestr(n,q.read(n))
