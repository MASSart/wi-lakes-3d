"""Rebuild sw.js. RUN THIS LAST, AFTER ANY CHANGE to an app file (index.html, a lake's json/png, levels.json ...), before committing:
    python3 tools/make_sw.py
sw.js lists every app file with a fingerprint of its contents. Phones download only files whose fingerprint changed, and refuse
a file that doesn't match, so a stale list means the update never reaches anyone. `--check` exits 1 if sw.js is out of date."""
import json,hashlib,os,sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
files=['index.html','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png','icon-maskable-512.png',
 'lakes.json','fish.json','landmarks.json','lakestats.json','regs.json','stocking.json','gauges.json','levels.json',
 'barlow-500.woff2','barlow-600.woff2','barlow-700.woff2','barlow-condensed-700.woff2']
for l in json.load(open('lakes.json')):
    if l.get('ready'): files+=[f for s in('.json','.png','_c.png','_u.png') if os.path.exists(f:=l['id']+s)]
H={f:hashlib.sha256(open(f,'rb').read()).hexdigest()[:16] for f in files}
out=open('tools/sw_template.js').read().replace('/*FILES*/{}',json.dumps(H,indent=0,separators=(',',':')))
if '--check' in sys.argv: sys.exit(0 if open('sw.js').read()==out else 'sw.js is out of date: run python3 tools/make_sw.py')
open('sw.js','w').write(out); print('sw.js:',len(H),'files')
