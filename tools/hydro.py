"""Fetch DNR 24K hydrography (lakes + streams) around a lake, in EPSG:3857."""
import json, subprocess, sys, os
H="https://dnrmaps.wi.gov/arcgis/rest/services/WT_SWDV/WY_INLAND_WATER_RESOURCES/MapServer"
def q(layer, **p):
    args=["curl","-s","--max-time","120","-G",f"{H}/{layer}/query"]
    base=dict(outSR="3857",f="json",returnGeometry="true",outFields="*")
    base.update(p)
    for k,v in base.items(): args+=["--data-urlencode",f"{k}={v}"]
    out=[];off=0
    while True:
        r=subprocess.run(args+["--data-urlencode",f"resultOffset={off}"],capture_output=True,text=True)
        d=json.loads(r.stdout); fs=d.get('features',[]); out+=fs; off+=len(fs)
        if not d.get('exceededTransferLimit') or not fs: return out
def lake(wbic):
    return q(3, where=f"WATERBODY_WBIC={wbic}")
def bbox(fs):
    xs=[x for f in fs for r in (f['geometry'].get('rings') or f['geometry'].get('paths')) for x,y in r]
    ys=[y for f in fs for r in (f['geometry'].get('rings') or f['geometry'].get('paths')) for x,y in r]
    return min(xs),min(ys),max(xs),max(ys)
def around(b, pad):
    x0,y0,x1,y1=b; dx=(x1-x0)*pad+300; dy=(y1-y0)*pad+300
    env=f"{x0-dx},{y0-dy},{x1+dx},{y1+dy}"
    kw=dict(geometry=env,geometryType="esriGeometryEnvelope",inSR="3857",spatialRel="esriSpatialRelIntersects",where="1=1")
    return q(3,**kw), q(2,**kw)
if __name__=="__main__":
    w=int(sys.argv[1]); os.makedirs("hydro",exist_ok=True)
    L=lake(w); b=bbox(L); nl,st=around(b,0.6)
    json.dump(dict(lake=L,lakes=nl,streams=st,bbox=b),open(f"hydro/{w}.json","w"))
    print(w,len(L),'lake polys',len(nl),'nearby',len(st),'streams',[round(v) for v in b])
