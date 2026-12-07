# Local (Claude container) step: clean + crop + palettize the 3 screenshots.  usage: python3 prep.py 4h.png 15m.png 5m.png
# Output: <k>.webp in cwd. Override crosshair rows/cols (screen coords) with env CROSS='{"15m":{"rows":[698],"cols":[1081]}}'
from PIL import Image
import numpy as np, io, collections, sys, os, json
BG=(15,15,15)
cfg={'4h':dict(box=(55,345,1155,905),paint=[(60,344,100,368)]),
 '15m':dict(box=(55,228,1296,905),paint=[(60,228,952,250),(60,250,505,346),(60,344,100,368)]),
 '5m':dict(box=(55,228,1320,905),paint=[(60,228,952,250),(60,250,505,346),(60,344,100,368)])}
cross=json.loads(os.environ.get('CROSS','{}'))
def grey(px):
    r,g,b=px[...,0],px[...,1],px[...,2]; return (r>90)&(r<236)&(abs(r-g)<14)&(abs(g-b)<14)
def prep(k,path):
    c=cfg[k]; a=np.array(Image.open(path).convert('RGB')).astype(int)
    for x0,y0,x1,y1 in c['paint']: a[y0:y1,x0:x1]=BG
    for y in cross.get(k,{}).get('rows',[]):
        for yy in (y-1,y,y+1): a[yy][grey(a[yy])]=BG
    for x in cross.get(k,{}).get('cols',[]):
        for xx in (x-1,x,x+1): a[:,xx][grey(a[:,xx])]=BG
    x0,y0,x1,y1=c['box']; return a[y0:y1,x0:x1].astype(np.uint8)
def palettize(arr,n=16):
    h,w,_=arr.shape; flat=arr.reshape(-1,3); keys=(flat[:,0].astype(int)<<16)|(flat[:,1].astype(int)<<8)|flat[:,2]
    cnt=collections.Counter(keys.tolist()); top=[k for k,_ in cnt.most_common(n)]
    pal=np.array([[(k>>16)&255,(k>>8)&255,k&255] for k in top]); uq=np.array(list(cnt.keys()))
    uc=np.array([[(k>>16)&255,(k>>8)&255,k&255] for k in uq]); idx=((uc[:,None,:]-pal[None,:,:])**2).sum(axis=2).argmin(axis=1)
    m=dict(zip(uq.tolist(),idx.tolist())); ind=np.array([m[k] for k in keys.tolist()],dtype=np.uint8).reshape(h,w)
    im=Image.fromarray(ind,'P'); im.putpalette(pal.astype(np.uint8).flatten().tolist()); return im
if __name__=='__main__':
    for k,p in zip(('4h','15m','5m'),sys.argv[1:4]):
        im=palettize(prep(k,p)); b=io.BytesIO(); im.save(b,'WEBP',lossless=True,quality=100,method=6)
        open(k+'.webp','wb').write(b.getvalue()); im.convert('RGB').save(k+'_crop.png'); print(k,len(b.getvalue()))
