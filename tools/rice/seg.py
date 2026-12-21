import sys,cv2,numpy as np
sys.path.insert(0,'/home/claude/wi-lakes-3d/tools')
import build as B; from levels import pair_ends,link_gaps
import json,os
W='/home/claude/work'
CROP={0:None,1:None,2:None}
def ink(p):
    g=cv2.rotate(B.scan(1516400,p),cv2.ROTATE_90_COUNTERCLOCKWISE); return g
if __name__=='__main__':
    for p in range(3):
        g=ink(p); print(p,g.shape); k=1400/max(g.shape); cv2.imwrite(f'/tmp/r{p}.png',cv2.resize(g,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)); print(k)
