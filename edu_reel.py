# edu_reel.py - illustrative-chart educational reel renderer for greenred.xau
# exec(urllib.request.urlopen(RAW_URL).read().decode()); then render(CFG, out='reel.mp4', audio=[clip paths per scene] or None)
import numpy as np, subprocess, os, re, random, glob
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1080, 1920, 30
BG=(15,15,15); WHITE=(245,245,245); GREY=(140,140,140); GOLD=(255,196,0)
UP=(38,166,154); DN=(239,83,80); ZFILL=(52,44,16)
def _font(sz, bold=True):
    names = (['LiberationSans-Bold.ttf','DejaVuSans-Bold.ttf'] if bold else ['LiberationSans-Regular.ttf','DejaVuSans.ttf'])
    for n in names:
        for p in glob.glob('/usr/share/fonts/**/'+n, recursive=True): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
_FC={}
def F(sz,b=True):
    if (sz,b) not in _FC: _FC[(sz,b)]=_font(sz,b)
    return _FC[(sz,b)]
def wrap(d, text, font, maxw):
    out=[]; cur=''
    for w in text.split():
        t=(cur+' '+w).strip()
        if d.textlength(t,font=font)<=maxw: cur=t
        else: out.append(cur); cur=w
    if cur: out.append(cur)
    return out
def ctext(d, text, y, font, fill, maxw=940, lead=1.2):
    for ln in wrap(d,text,font,maxw):
        w=d.textlength(ln,font=font); d.text(((W-w)/2,y),ln,font=font,fill=fill)
        y+=int(font.size*lead)
    return y
def make_candles(wps, segs, seed):
    rnd=random.Random(seed); closes=[wps[0]]
    for a,b,n in zip(wps,wps[1:],segs):
        for i in range(1,n+1):
            closes.append(a+(b-a)*i/n+rnd.uniform(-0.35,0.35))
    cs=[]; prev=closes[0]
    for c in closes[1:]:
        o=prev; hi=max(o,c)+rnd.uniform(0.1,0.5); lo=min(o,c)-rnd.uniform(0.1,0.5)
        cs.append((o,hi,lo,c)); prev=c
    return cs
CH=(60,520,1020,1380)
def draw_chart(d, sc, prog):
    cs=sc['_c']; x0,y0,x1,y1=CH
    lo=min(c[2] for c in cs)-1.5; hi=max(c[1] for c in cs)+1.5
    py=lambda p: y1-(p-lo)/(hi-lo)*(y1-y0)
    n=len(cs); step=(x1-x0)/n; cw=step*0.6
    z=sc.get('zone')
    if z:
        zx=x0+z['i0']*step
        d.rectangle([zx,py(z['hi']),x1,py(z['lo'])],fill=ZFILL,outline=GOLD,width=3)
        d.text((zx+12,py(z['hi'])+8),sc.get('zone_label','ORDER BLOCK'),font=F(30),fill=GOLD)
    shown=int(n*prog+0.999)
    for i,(o,h,l,c) in enumerate(cs[:shown]):
        x=x0+i*step+step/2; col=UP if c>=o else DN
        d.line([x,py(h),x,py(l)],fill=col,width=3)
        d.rectangle([x-cw/2,py(max(o,c)),x+cw/2,max(py(min(o,c)),py(max(o,c))+2)],fill=col)
    for (i,p,txt) in sc.get('marks',[]):
        if i<shown:
            x=x0+i*step+step/2; y=py(p)
            d.ellipse([x-26,y-26,x+26,y+26],outline=WHITE,width=4)
            tw=d.textlength(txt,font=F(34)); tx=min(max(x-tw/2,20),W-tw-20)
            d.text((tx,y+36),txt,font=F(34),fill=WHITE)
def frame_scene(sc, t, dur):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    d.text((60,70),'@greenred.xau',font=F(36),fill=GREY)
    kind=sc['kind']
    if kind=='hook':
        k=min(1,t/0.5)
        y=ctext(d,sc['head'],520,F(96),WHITE,lead=1.25)
        y+=40; d.rectangle([(W-int(300*k))/2,y,(W+int(300*k))/2,y+10],fill=GOLD)
        ctext(d,sc['sub'],y+60,F(52,False),GREY)
    elif kind=='reason':
        d.text((60,170),sc['tag_top'],font=F(40),fill=GOLD)
        y=ctext(d,sc['head'],240,F(78),WHITE,maxw=960,lead=1.2)
        if sc.get('banner'):
            bw=d.textlength(sc['banner'],font=F(44)); d.rounded_rectangle([60,y+10,60+bw+50,y+80],radius=14,fill=DN)
            d.text((85,y+16),sc['banner'],font=F(44),fill=WHITE)
        draw_chart(d,sc,min(1,t/(dur*0.75)))
        ctext(d,sc['sub'],1430,F(48,False),WHITE,maxw=940,lead=1.25)
    elif kind=='close':
        y=ctext(d,sc['head'],300,F(84),WHITE,lead=1.25)
        yy=y+60
        for letter,txt in zip('ABC',sc['opts']):
            d.rounded_rectangle([80,yy,1000,yy+150],radius=24,outline=GOLD,width=4)
            d.text((120,yy+36),letter,font=F(80),fill=GOLD)
            d.text((230,yy+48),txt,font=F(48,False),fill=WHITE); yy+=190
        ctext(d,sc['sub'],yy+30,F(52),GOLD)
    ctext(d,'Educational only, not financial advice. Charts are illustrative.',1810,F(28,False),GREY,maxw=960)
    return im
def _dur(path):
    r=subprocess.run([FF,'-i',path],capture_output=True,text=True).stderr
    m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',r); return int(m[1])*3600+int(m[2])*60+float(m[3])
def render(CFG, out='reel.mp4', audio=None):
    scs=CFG['scenes']
    for i,s in enumerate(scs):
        if s['kind']=='reason': s['_c']=make_candles(s['wps'],s['segs'],s.get('seed',i+3))
        s['dur']=s.get('min',3.0)
        if audio and i<len(audio): s['dur']=max(s['dur'],_dur(audio[i])+0.5)
    total=sum(s['dur'] for s in scs)
    assert total<=45,'too long %.1f'%total
    tmp='_silent.mp4'
    p=subprocess.Popen([FF,'-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for s in scs:
        for f in range(int(s['dur']*FPS)):
            p.stdin.write(frame_scene(s,f/FPS,s['dur']).tobytes())
    p.stdin.close(); p.wait()
    if audio:
        cmd=[FF,'-y','-i',tmp]; flt=[]; lab=[]
        for i,a in enumerate(audio):
            cmd+=['-i',a]; ms=int(sum(s['dur'] for s in scs[:i])*1000+250)
            flt.append(f'[{i+1}:a]adelay={ms}|{ms}[a{i}]'); lab.append(f'[a{i}]')
        flt.append(''.join(lab)+f'amix=inputs={len(audio)}:normalize=0,loudnorm=I=-16:TP=-1.5[aout]')
        cmd+=['-filter_complex',';'.join(flt),'-map','0:v','-map','[aout]','-c:v','copy','-c:a','aac','-shortest',out]
        subprocess.run(cmd,stderr=subprocess.DEVNULL,check=True)
    else: os.replace(tmp,out)
    return total
