import json, re, subprocess, sys, tempfile
from pathlib import Path
from datetime import datetime, timezone
import requests
BASE='https://avaandmed.keskkonnaportaal.ee'
body={'filter':{'isEqual':{'field':'$contentType','value':'0102FB03'}}}
r=requests.post(BASE+'/api/lists/active/items/query',json=body,timeout=60); r.raise_for_status(); data=r.json()
docs=data['documents']
if len(docs)<data['numFound']: raise RuntimeError('Incomplete listing; pagination required')
valid=[d for d in docs if re.fullmatch(r'swan_\d{10}\.nc',d['metadata'].get('RMFileName','')) and d['metadata'].get('RMStatus')=='Captured']
d=max(valid,key=lambda d:d['metadata']['RMFileName']); name=d['metadata']['RMFileName']; run=datetime.strptime(name[5:15],'%Y%m%d%H').replace(tzinfo=timezone.utc)
out=Path('swan.json')
if out.exists() and datetime.fromisoformat(json.loads(out.read_text())['model_run'])>=run:
    print('Already up to date:',name); sys.exit(0)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/name
    with requests.get(BASE+f"/_vti_bin/RmApi.svc/active/items/{d['id']}/files/0",stream=True,timeout=(30,180)) as r:
        r.raise_for_status()
        with path.open('wb') as f:
            for chunk in r.iter_content(1024*1024): f.write(chunk)
    if path.stat().st_size!=int(d['metadata']['RMFileSize']): raise RuntimeError('File size mismatch')
    subprocess.run([sys.executable,'swan_extract.py',str(path),str(out)],check=True)
print('Updated:',name)
