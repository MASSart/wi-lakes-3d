import cv2,numpy as np
def masks(i):
    im=cv2.imread(f'p{i}.jpg').astype(int); b,g,r=im[...,0],im[...,1],im[...,2]
    water=(b>=225)&(r<200)&(b-r>40)
    gb=(abs(r-176)<14)&(abs(g-208)<12)&(abs(b-216)<12)
    line=(r<110)&(g<120)&(b<130)
    landish=~(water|gb|line)
    return im,water,gb,line,landish
