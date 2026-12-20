"""GPS positions of section corners (Public Land Survey) from the DNR section layer, EPSG:3857."""
import json,subprocess,numpy as np,os
U="https://dnrmaps.wi.gov/arcgis/rest/services/DW_Map_Dynamic/EN_PLSS_Boundaries_WTM_Ext/MapServer/1/query"
CACHE='/home/claude/work/hydro/plss_cache.json'
def sections(t,r,secs,rdir=4):
    c=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    out={}
    need=[s for s in secs if f'{t}-{r}-{s}' not in c]
    if need:
        w=f"PLSS_TWN_ID={t} AND PLSS_RNG_ID={r} AND PLSS_RNG_DIR_NUM_CODE={rdir} AND PLSS_SCTN_ID IN ({','.join(map(str,need))})"
        q=subprocess.run(["curl","-s","--max-time","60","-G",U,"--data-urlencode",f"where={w}","--data-urlencode","outFields=PLSS_SCTN_ID","--data-urlencode","outSR=3857","--data-urlencode","f=json"],capture_output=True,text=True)
        for f in json.loads(q.stdout).get('features',[]):
            c[f"{t}-{r}-{f['attributes']['PLSS_SCTN_ID']}"]=f['geometry']['rings']
        json.dump(c,open(CACHE,'w'))
    return {s:c.get(f'{t}-{r}-{s}') for s in secs}
def corner(spec):
    """spec like '35N6E:9,10,15,16' or across ranges '35N6E:1,12|35N7E:6,7' -> common corner point."""
    groups=[]
    for part in spec.split('|'):
        tr,ss=part.split(':'); t=int(tr.split('N')[0]); r=int(tr.split('N')[1].rstrip('E'))
        for s,rings in sections(t,r,[int(x) for x in ss.split(',')]).items():
            if rings is None: raise SystemExit(f'no section {t}N{r}E {s}')
            groups.append(np.vstack([np.array(rg) for rg in rings]))
    # point minimizing max distance to every section's vertex set
    best=None
    for p in groups[0]:
        d=max(np.min(np.hypot(*(g-p).T)) for g in groups[1:])
        if best is None or d<best[0]: best=(d,p)
    return best[1],best[0]
if __name__=='__main__':
    import sys; p,err=corner(sys.argv[1]); print(p,round(err,1))
