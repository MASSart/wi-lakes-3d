import sys,numpy as np,cv2
from solveb import run
from rt import NP
from scipy import ndimage as nd
from concurrent.futures import ProcessPoolExecutor
def job(a):
    N=run(a); lab=N['lab']; w=N['wat']; R=np.zeros(lab.shape,np.uint8); b=N['band'][lab]; ok=w&(b>0); R[ok]=b[ok]
    # ink inside water takes the band of the nearest area
    i=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); m=w&~ok; R[m]=R[i[0][m],i[1][m]]
    dk=N['dark']; thick=cv2.erode(dk,np.ones((3,3),np.uint8)); 
    np.savez_compressed('out_%s.npz'%a,R=R,void=N['void'],dark=dk,x0=N['x0'],y1=N['y1'],px=N['px'],lake=N['lake'],wat=w); return a
if __name__=='__main__':
    L=sys.argv[1:] or [l+str(i) for l in NP for i in range(NP[l])]
    with ProcessPoolExecutor(2) as ex: print(list(ex.map(job,L)))
