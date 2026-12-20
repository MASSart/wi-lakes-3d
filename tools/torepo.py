"""Merge integrated.json lakes into the app repo (lakes.json, fish.json, landmarks.json, sw.js, README table)."""
import json,re,os
os.chdir('/home/claude/wi-lakes-3d')
I=json.load(open('/home/claude/work/integrated.json'))
lakes=json.load(open('lakes.json')); ids={l['id'] for l in lakes}
for o in I:
    if o['id'] not in ids: lakes.append(dict(id=o['id'],name=o['name'],county=o['county'],ready=True))
ready=sorted([l for l in lakes if l['ready']],key=lambda l:l['name'].replace('Lake ','')); lakes=ready+[l for l in lakes if not l['ready']]
json.dump(lakes,open('lakes.json','w'),indent=1)
F=json.load(open('fish.json'))
for o in I: F['lakes'][o['id']]=dict(clarity=o['clarity'],weedMaxFt=min(16,o['weed']),dnr=o['fish'])
lines=['{','  "source": '+json.dumps(F['source'])+',','  "lakes": {']; ks=list(F['lakes'])
for i,k in enumerate(ks): lines.append(f'    {json.dumps(k)+":":<17}'+json.dumps(F['lakes'][k])+(',' if i<len(ks)-1 else ''))
open('fish.json','w').write('\n'.join(lines+['  }','}'])+'\n')
LM=json.load(open('landmarks.json'))
for o in I: LM['lakes'][o['id']]=[{k:(round(v,8) if isinstance(v,float) else v) for k,v in m.items() if k!='dnrId'} for m in o['landmarks']]
json.dump(LM,open('landmarks.json','w'),indent=1)
sw=open('sw.js').read(); v=int(re.search(r"wi-lakes-v(\d+)",sw).group(1)); sw=sw.replace(f"wi-lakes-v{v}",f"wi-lakes-v{v+1}")
m=re.search(r"const CORE = \[(.*?)\];",sw,re.S); have=set(re.findall(r"'([^']+)'",m.group(1)))
add=[o['id']+s for o in I for s in ['.json','.png','_c.png','_u.png'] if os.path.exists(o['id']+s) and o['id']+s not in have]
if add: sw=sw[:m.end(1)].rstrip()+",\n  "+", ".join(f"'{a}'" for a in add)+"\n"+sw[m.end(1):]
open('sw.js','w').write(sw)
r=open('README.md').read()
rows=''.join(f"| {o['name']} | {o['year']}, 1 sheet | {o['meta']['dnrAcres']:,.0f} / {o['meta']['modelAcres']:,.0f} | {o['meta']['dnrMaxFt']:.0f} / {o['meta']['modelMaxFt']:.0f} ft |\n" for o in I if f"| {o['name']} |" not in r)
i=r.index("\n\nLake Alice"); r=r[:i]+"\n"+rows.rstrip("\n")+r[i:] if rows else r
open('README.md','w').write(r)
print('cache v',v+1,len(add),'files;',len(ready),'lakes ready')
