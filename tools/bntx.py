"""BNTX (Switch texture) locate / decode / replace."""
import struct, numpy as np, texture2ddecoder as td
from functools import lru_cache
FMT={0x2d:("ASTC",4,4,16),0x2e:("ASTC",5,4,16),0x2f:("ASTC",5,5,16),0x30:("ASTC",6,5,16),0x31:("ASTC",6,6,16),0x32:("ASTC",8,5,16),0x33:("ASTC",8,6,16),0x34:("ASTC",8,8,16),0x35:("ASTC",10,5,16),0x36:("ASTC",10,6,16),0x37:("ASTC",10,8,16),0x38:("ASTC",10,10,16),0x39:("ASTC",12,10,16),0x3a:("ASTC",12,12,16),0x3f:("BC6",4,4,16),0x0b:('RGBA8',1,1,4),0x02:('R8',1,1,1),0x1a:('BC1',4,4,8),0x1b:('BC2',4,4,16),0x1c:('BC3',4,4,16),0x1d:('BC4',4,4,8),0x1e:('BC5',4,4,16),0x20:('BC7',4,4,16)}
@lru_cache(64)
def swz(wb,hb,bpp,bhl):
    """index map: linear block -> byte offset in block-linear surface"""
    bh=1<<bhl; gw=(wb*bpp+63)//64
    y,x=np.mgrid[0:hb,0:wb]; xb=x*bpp
    gob=(y//(8*bh))*gw*bh*512+(xb//64)*bh*512+((y%(8*bh))//8)*512
    X=xb%64; Y=y%8
    off=gob+((X&32)<<3)+((Y&6)<<5)+((X&16)<<1)+((Y&1)<<4)+(X&15)
    return off
class Tex:
    def __init__(s,buf,o):
        """o = absolute offset of a BNTX header within buf"""
        s.o=o; assert buf[o:o+4]==b'BNTX'
        cnt,=struct.unpack_from('<I',buf,o+0x24); arr,=struct.unpack_from('<Q',buf,o+0x28)
        assert cnt==1
        bi,=struct.unpack_from('<Q',buf,o+arr); s.bi=bi=o+bi; assert buf[bi:bi+4]==b'BRTI',buf[bi:bi+4]
        s.flags,s.dim,s.tile,s.swiz,s.mips,s.samp,_,s.fmt,s.access,s.w,s.h,s.d,s.layers,s.tl=struct.unpack_from('<BBHHHHHIIiiiii',buf,bi+0x10)
        s.size,s.align=struct.unpack_from('<II',buf,bi+0x50)
        s.comp=tuple(buf[bi+0x58:bi+0x5c])
        po,=struct.unpack_from('<Q',buf,bi+0x70); s.dp=o+struct.unpack_from('<Q',buf,o+po)[0]
        s.mipo=[o+struct.unpack_from('<Q',buf,o+po+8*i)[0] for i in range(s.mips)]
        s.f=FMT[s.fmt>>8]
        no,=struct.unpack_from('<Q',buf,bi+0x60); l,=struct.unpack_from('<H',buf,o+no); s.name=bytes(buf[o+no+2:o+no+2+l]).decode()
    def layout(s,m=0):
        n,bw,bh,bpp=s.f; w=max(1,s.w>>m); h=max(1,s.h>>m); wb=(w+bw-1)//bw; hb=(h+bh-1)//bh
        bhl=s.tl&7
        while bhl>0 and hb<=(8<<bhl)//2: bhl-=1
        return w,h,wb,hb,bpp,bhl
    def linear(s,buf,m=0):
        w,h,wb,hb,bpp,bhl=s.layout(m)
        if s.tile==1: raise NotImplementedError('linear')
        off=swz(wb,hb,bpp,bhl); a=np.frombuffer(buf,np.uint8)[s.mipo[m]:]
        need=int(off.max())+bpp
        if len(a)<need: a=np.pad(a,(0,need-len(a)))
        return a[(off[...,None]+np.arange(bpp))].reshape(-1).tobytes()
    def decode(s,buf,m=0):
        w,h,wb,hb,bpp,bhl=s.layout(m); l=s.linear(buf,m); n=s.f[0]
        if n=='RGBA8': return np.frombuffer(l,np.uint8).reshape(h,w,4).copy()
        if n=='R8': return np.repeat(np.frombuffer(l,np.uint8).reshape(h,w,1),4,2)
        bw,bh=s.f[1],s.f[2]; W,H=wb*bw,hb*bh
        if n=='ASTC':
            return np.frombuffer(td.decode_astc(l,W,H,bw,bh),np.uint8).reshape(H,W,4)[:h,:w,[2,1,0,3]].copy()
        fn={'BC1':td.decode_bc1,'BC3':td.decode_bc3,'BC4':td.decode_bc4,'BC5':td.decode_bc5,'BC7':td.decode_bc7}[n]
        return np.frombuffer(fn(l,W,H),np.uint8).reshape(H,W,4)[:h,:w,[2,1,0,3]].copy()
def find_all(buf):
    r=[];i=buf.find(b'BNTX\0\0\0\0')
    while i>=0:
        r.append(Tex(buf,i)); i=buf.find(b'BNTX\0\0\0\0',i+8)
    return r
