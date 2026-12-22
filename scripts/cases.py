"""List the test records packed in a sel4test image: 32-byte name, two pointers, type, enabled."""
import re,struct,sys
from pathlib import Path
def records(path):
    b=Path(path).read_bytes(); out={}
    for m in re.finditer(rb'[A-Z][A-Za-z0-9_]{3,30}\0',b):
        off=m.start()
        if off%4 or off+64>len(b): continue
        name,desc,fn,typ,en=struct.unpack_from('<32sQQQQ',b,off)
        text=name.rstrip(b'\0')
        if re.fullmatch(rb'[A-Za-z0-9_]+',text) and en in(0,1) and 0x1000<desc<1<<32 and 0x1000<fn<1<<32 and typ<1<<32: out[text.decode()]=en
    return out
if __name__=='__main__':
    for p in sys.argv[1:]:
        r=records(p); print(p,len(r),'named',sum(r.values()),'enabled')
