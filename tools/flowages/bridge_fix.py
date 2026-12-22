"""Bridge Lake south bay: the DNR sheet shows 3 ft there with no 5 ft line, but stump circles and marsh-edge dashes were traced as
5-7 ft holes. Smooth those spots over from the water around them. Run from the repo folder, then tools/make_sw.py."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
a=np.array(Image.open('bridge.png').convert('L')); w=a<255; d=a.astype(float)/5
l,n=nd.label(w&(d>=5)); main=np.bincount(l[l>0]).argmax(); fix=np.zeros_like(w)
for i in range(1,n+1):
    ys=np.where(l==i)[0]
    if i!=main and ys.min()>=525: fix|=l==i
fix=nd.binary_dilation(fix,iterations=9)&w&(l!=main)&(np.indices(w.shape)[0]>=515)
v=np.where(w,d,0.); v[fix]=2
for _ in range(4000):
    s=(np.roll(v,1,0)+np.roll(v,-1,0)+np.roll(v,1,1)+np.roll(v,-1,1))/4; v[fix]=s[fix]
o=a.copy(); o[fix]=np.round(np.minimum(v[fix],d.max())*5).astype(np.uint8)
print('pixels',fix.sum(),'deepest there: before %.1f after %.1f'%(d[fix].max(),v[fix].max()),'mean %.2f -> %.2f'%(d[w].mean(),(o[w]/5).mean()))
assert ((o<255)==w).all(); Image.fromarray(o).save('bridge.png')
