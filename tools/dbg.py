import sys,json,numpy as np,cv2
w,page=sys.argv[1],sys.argv[2]; z=np.load(f'hydro/{w}_p{page}_lv.npz'); lab=z['lab']
rng=np.random.default_rng(1); col=rng.integers(60,255,(lab.max()+1,3)).astype(np.uint8); col[0]=255
v=col[lab]
y0,y1,x0,x1=[int(a) for a in sys.argv[3:7]] if len(sys.argv)>6 else (0,lab.shape[0],0,lab.shape[1])
v=v[y0:y1,x0:x1]; k=1000/max(v.shape[:2]); cv2.imwrite('img/dbg.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST))
