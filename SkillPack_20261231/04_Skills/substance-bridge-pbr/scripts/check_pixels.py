"""Read-only PNG 4x1 RGBA8 fixture checker, supports standard row filters."""
import struct, zlib, sys
from pathlib import Path
expected = [(64,128,192,0),(63,127,191,1),(61,126,193,127),(64,128,192,255)]
def paeth(a,b,c):
    p=a+b-c; pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
    return a if pa<=pb and pa<=pc else b if pb<=pc else c

def decode(p):
    d=Path(p).read_bytes()
    assert d[:8]==b"\x89PNG\r\n\x1a\n","PNG signature"
    offset=8; chunks=[]; hdr=None
    while offset+12<=len(d):
        n=struct.unpack(">I",d[offset:offset+4])[0]
        typ=d[offset+4:offset+8]; data=d[offset+8:offset+8+n]
        crc=struct.unpack(">I",d[offset+8+n:offset+12+n])[0]
        assert zlib.crc32(typ+data)&0xffffffff==crc,"CRC"
        offset+=n+12
        if typ==b"IHDR": hdr=struct.unpack(">IIBBBBB",data)
        if typ==b"IDAT": chunks.append(data)
        if typ==b"IEND": break
    assert hdr==(4,1,8,6,0,0,0), f"unexpected format {hdr}"
    s=zlib.decompress(b"".join(chunks)); assert len(s)==17
    f=s[0]; assert f in range(5)
    row=[]
    for i,x in enumerate(s[1:]):
        a=row[i-4] if i>=4 else 0; b=c=0
        row.append((x+[0,a,b,(a+b)//2,paeth(a,b,c)][f])%256)
    return [tuple(row[i:i+4]) for i in range(0,16,4)]
if __name__=="__main__":
    actual=decode(sys.argv[1])
    print(actual)
    if actual!=expected: raise SystemExit("FAIL: independent channel bytes changed")
    print("PASS: 4 exact RGBA tuples; no display compositing")
