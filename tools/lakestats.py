"""Rebuild lakestats.json (depth histogram, drop-off share, size, center) for the Best-lakes ranking. Run in the repo folder after adding lakes."""
import json,numpy as np,cv2,math
out={}
for l in [l for l in json.load(open('lakes.json')) if l['ready']]:
    m=json.load(open(l['id']+'.json')); g=cv2.imread(m['grid']['file'],0).astype(float); w=g<255
    D=np.where(w,g/m['grid']['scale'],np.nan); mpp=m['grid']['px']*math.cos(math.radians(m['center']['lat']))
    gy,gx=np.gradient(np.nan_to_num(D,nan=0)); sl=np.hypot(gx,gy)/mpp*10
    inner=cv2.erode(w.astype(np.uint8),np.ones((3,3),np.uint8))>0
    mx=int(np.ceil(np.nanmax(D))); h=np.histogram(D[w],bins=np.arange(0,mx+2))[0]; h=h/h.sum()
    out[l['id']]=dict(hist=[round(float(x),4) for x in h],drop=round(float(((sl>1.2)&inner).sum()/inner.sum()),3),acres=round(m['modelAcres']),maxFt=round(m['modelMaxFt']),lat=round(m['center']['lat'],5),lon=round(m['center']['lon'],5),name=m['name'],hydro=m.get('hydroType'))
json.dump(out,open('lakestats.json','w'),separators=(',',':'))
