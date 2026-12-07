# Local step: pack 4h/15m/5m .webp into data.txt (copy its text into the workbench call as DATA). usage: python3 pack.py
import base64,zlib,hashlib
out=[]
for k in ('4h','15m','5m'):
    b=open(k+'.webp','rb').read(); e=base64.b64encode(b).decode(); ls=[e[i:i+72] for i in range(0,len(e),72)]
    out.append(f'#{k} {len(ls)} {hashlib.sha256(b).hexdigest()[:16]}')
    out+= [f'{i:03d} {zlib.crc32(l.encode()):08x} {l}' for i,l in enumerate(ls)]
open('data.txt','w').write('\n'.join(out)+'\n'); print(len(out),'lines')
