"""Verify the actual exported PNG bytes and report ID contamination in top-down image space.
Usage: python check_saved_maps.py <output-dir>; needs Pillow/numpy.
"""
from pathlib import Path
import json,sys
from PIL import Image
import numpy as np
D=Path(sys.argv[1])
def read(name):
    with Image.open(D/(name+".png")) as im:
        assert im.size==(256,256)
        return np.array(im.convert("RGB"),dtype=np.int32)
def check(name,ok):
    assert ok,name
    print("PASS",name)
def roi(a): return a[35:221,35:221]
def rates(a):
    a=roi(a);return ((a[:,:,1]>229)&(a[:,:,0]<26)).mean(),((a[:,:,0]>229)&(a[:,:,1]<26)).mean()
r=json.loads((D/"results.json").read_text())
for name,key in [("01_ID_Correct","intended_hit"),("02_ID_TooShort","short_hit"),("03_ID_CrossBake","cross_hit")]:
    green,red=rates(read(name))
    check(name+" saved coverage agrees",abs(green-r[key])<1e-7)
    if key=="cross_hit":
        check("saved foreign-source proportion agrees",abs(red-r["cross_red"])<1e-7)
a=roi(read("04_N_GL"));b=roi(read("05_N_DX"))
check("PNG R/B identical",np.array_equal(a[:,:,[0,2]],b[:,:,[0,2]]))
delta=np.abs(a[:,:,1]+b[:,:,1]-255)
check("PNG G flips within two quantization levels",delta.max()<=2)
check("PNG margin decoded correct",read("01_ID_Correct")[128,28,1]<26 and read("06_ID_Pad8")[128,28,1]>229)
ao=roi(read("07_AO"))
check("PNG AO non-flat grayscale",np.array_equal(ao[:,:,0],ao[:,:,1]) and np.array_equal(ao[:,:,1],ao[:,:,2]) and ao.max()-ao.min()>5)
