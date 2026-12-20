"""Bend a lined-up old map onto the true shoreline (old hand-drawn maps are stretched in places)."""
import numpy as np, cv2, json, math, os
from scipy.interpolate import RBFInterpolator
from georef import apply
def fit(gray, M, target_pts, iters=4, R=40, thick=True, bold=0):
    dark=(gray<128).astype(np.uint8)
    if bold:
        dark=cv2.morphologyEx(dark,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(bold,bold)))
    elif thick:
        t=cv2.morphologyEx(dark,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
        if t.sum()>0.2*dark.sum()*0.1: dark=t
    dt,lab=cv2.distanceTransformWithLabels(1-dark,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.where(dark>0); lut=np.zeros((lab.max()+1,2),np.float32); lut[lab[ys,xs]]=np.c_[xs,ys]
    P=target_pts[::max(1,len(target_pts)//400)]
    disp=np.zeros((len(P),2)); h,w=gray.shape
    for it in range(iters):
        q=apply(M,P)+disp; x=np.clip(q[:,0],0,w-1).astype(int); y=np.clip(q[:,1],0,h-1).astype(int)
        near=lut[lab[y,x]]; d=near-q; ok=np.hypot(*d.T)<R*(1-0.5*it/iters)
        newd=disp.copy(); newd[ok]+=d[ok]
        sm=[3e3,1.5e3,8e2,6e2][min(it,3)]*len(P)/400
        rbf=RBFInterpolator(P,newd,kernel='thin_plate_spline',smoothing=sm)
        disp=rbf(P)
    return dict(P=P.tolist(),D=disp.tolist())
def field(tp, X, Y, step=8):
    """Displacement (scan px) at world grids X,Y (2-D arrays), computed coarse then resized."""
    P=np.array(tp['P']); D=np.array(tp['D']); rbf=RBFInterpolator(P,D,kernel='thin_plate_spline',smoothing=0)
    H,W=X.shape; xs=X[::step,::step]; ys=Y[::step,::step]
    d=rbf(np.c_[xs.ravel(),ys.ravel()]).reshape(xs.shape+(2,)).astype(np.float32)
    du=cv2.resize(d[...,0],(W,H),interpolation=cv2.INTER_LINEAR); dv=cv2.resize(d[...,1],(W,H),interpolation=cv2.INTER_LINEAR)
    return du,dv
