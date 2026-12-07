import numpy as np
from PIL import Image
def from_ascii(rows,key):
    h=len(rows); w=max(len(r) for r in rows)
    a=np.zeros((h,w,4),np.uint8)
    for y,r in enumerate(rows):
        for x,ch in enumerate(r):
            if ch in key and key[ch] is not None: a[y,x,:3]=key[ch]; a[y,x,3]=255
    return Image.fromarray(a,'RGBA')
