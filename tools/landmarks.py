import subprocess,re,html,json,sys,math
def get(u): return subprocess.run(["curl","-s","--max-time","60",u],capture_output=True,text=True).stdout
def flat(s): t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' | ',s))); return re.sub(r'(\| *)+','| ',t)
def field(t,k):
    m=re.search(r'\| '+re.escape(k)+r' \| ([^|]*)\|',t); return m.group(1).strip() if m else ''
def landings(w):
    s=get(f"https://apps.dnr.wi.gov/lakes/lakepages/LakeDetail.aspx?wbic={w}&page=boating")
    ids=re.findall(r'boats\.aspx\?ID=(\d+)',s); out=[]
    for i in dict.fromkeys(ids):
        t=flat(get(f"https://dnrmaps.wi.gov/LF_ShowDetails/boats.aspx?ID={i}"))
        try: lat=float(field(t,'Latitude')); lon=float(field(t,'Longitude'))
        except: continue
        name=field(t,'Landing Name'); typ=field(t,'Landing Type'); surf=field(t,'Launch Surface'); lanes=field(t,'No. of Launch Lanes')
        stalls=field(t,'No. of Vehicle and Trailer Stalls'); cm=field(t,'Comments'); mgr=field(t,'Manager Name')
        bits=[]
        if typ: bits.append(f"{(surf+' ' if surf and surf.lower()!='none' else '').lower()}{typ.lower()}".strip())
        if lanes and lanes not in ('0',''): bits.append(f"{lanes} lane{'s' if lanes!='1' else ''}")
        if stalls and stalls not in ('0','None'): bits.append(f"parking for {stalls} trailers")
        note=(', '.join(bits).capitalize()+'.') if bits else ''
        if mgr: note+=f" Run by {mgr}."
        if cm: note+=' '+cm.split('. ')[0].rstrip('.')+'.'
        out.append(dict(type='landing',name=name,lat=lat,lon=lon,note=note.strip(),dnrId=int(i)))
    return out
def dams(lake_fs, maxdist=250):
    """DNR dams within maxdist m of the lake outline."""
    from pyproj import Transformer
    import numpy as np
    tr=Transformer.from_crs(3857,4326,always_xy=True)
    P=np.vstack([np.array(r) for f in lake_fs for r in f['geometry']['rings']])
    x0,y0=P.min(0); x1,y1=P.max(0); pad=maxdist*1.5
    U="https://dnrmaps.wi.gov/arcgis/rest/services/WT_SWDV/WT_Dam_and_Floodplain_WTM_Ext_v2/MapServer/1/query"
    r=subprocess.run(["curl","-s","--max-time","60","-G",U,"--data-urlencode",f"geometry={x0-pad},{y0-pad},{x1+pad},{y1+pad}","--data-urlencode","geometryType=esriGeometryEnvelope",
      "--data-urlencode","inSR=3857","--data-urlencode","outSR=3857","--data-urlencode","where=1=1","--data-urlencode","outFields=*","--data-urlencode","f=json"],capture_output=True,text=True)
    out=[]
    for f in json.loads(r.stdout).get('features',[]):
        X,Y=f['geometry']['x'],f['geometry']['y']; d=np.hypot(P[:,0]-X,P[:,1]-Y).min()*math.cos(math.radians(45.5))
        if d>maxdist: continue
        a=f['attributes']; nm=(a.get('POPULAR_NAME') or a.get('OFFICIAL_NAME') or 'Dam').title().replace("'S","'s")
        size=(a.get('SIZE_DISPLAY') or '').lower(); own=a.get('OWNER_NAME') or ''
        lon,lat=tr.transform(X,Y)
        note=f"{size.capitalize()+' dam' if size else 'Dam'}{' owned by '+own.title() if own else ''}. Current near a dam keeps ice thin or open, so stay well back."
        out.append(dict(type='dam',name=nm if 'dam' in nm.lower() else nm+' Dam',lat=round(lat,6),lon=round(lon,6),note=note,x=X,y=Y,size=size))
    return out
if __name__=='__main__':
    print(json.dumps(landings(int(sys.argv[1])),indent=1))
