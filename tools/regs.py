"""Add/refresh DNR regulations for given lake ids (or all) in repo regs.json."""
import json,subprocess,re,html,sys
R='/home/claude/wi-lakes-3d'
keep={'Walleye, Sauger, And Hybrids','Northern Pike','Muskellunge And Hybrids','Panfish','Largemouth Bass','Largemouth Bass And Smallmouth Bass','Smallmouth Bass','Bullheads','Catfish','Cisco And Whitefish','Rock, Yellow, And White Bass','Lake Sturgeon'}
regs=json.load(open(f'{R}/regs.json')); st=json.load(open(f'{R}/lakestats.json'))
ids=sys.argv[1:] or [l['id'] for l in json.load(open(f'{R}/lakes.json')) if l['ready']]
for lid in ids:
    w=json.load(open(f'{R}/{lid}.json'))['wbic']; u=f"https://apps.dnr.wi.gov/fisheriesmanagement/Public/LakeRegulation/Details?WBIC={w}"
    s=subprocess.run(["curl","-s","--max-time","60",u],capture_output=True,text=True).stdout
    rows=[]
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',s,re.S):
        tds=[html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',td))).strip() for td in re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)]
        if len(tds)>=3 and tds[0] in keep: rows.append(tds[:3])
    t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' | ',s))); t=re.sub(r'(\| *)+','| ',t)
    m=re.search(r'General Waterbody Restrictions \|(.*?)\| Fishing Regulations',t); g=[x.strip() for x in m.group(1).split('|') if x.strip()] if m else []
    old=regs['lakes'].get(lid,{})
    regs['lakes'][lid]=dict(url=u,general=g,rows=rows,winterkill=old.get('winterkill'),shallow=st[lid]['maxFt']<=12); print(lid,len(rows))
json.dump(regs,open(f'{R}/regs.json','w'),indent=1)
