# greenred-reel renderer. Caller defines DATA (packed images) and CFG (dict) first, then exec()s this file in the Composio workbench.
import subprocess,sys,base64,zlib,hashlib,io,os,json,re,time,urllib.request,string
t0=time.time()
subprocess.run([sys.executable,'-m','pip','install','-q','imageio-ffmpeg'],check=True)
import imageio_ffmpeg; FF=imageio_ffmpeg.get_ffmpeg_exe()
AL=string.ascii_letters+string.digits+'+/'
def crc(s): return f'{zlib.crc32(s.encode()):08x}'
def fix(d,c):
    if crc(d)==c: return d
    for i in range(len(d)):
        for ch in AL:
            x=d[:i]+ch+d[i+1:]
            if crc(x)==c: return x
    for i in range(len(d)):
        x=d[:i]+d[i+1:]
        if crc(x)==c: return x
    for i in range(len(d)+1):
        for ch in AL:
            x=d[:i]+ch+d[i:]
            if crc(x)==c: return x
    return None
files={};hdr={}
for ln in DATA.strip().split('\n'):
    if ln.startswith('#'):
        n,cnt,sh=ln[1:].split(); hdr[n]=(int(cnt),sh); files[n]=[]
    else:
        p=ln.split(' ',2); d=fix(p[2].strip(),p[1])
        if d is None: raise SystemExit('UNREPAIRABLE line '+n+' '+ln[:12])
        files[n].append(d)
for n in list(files):
    assert len(files[n])==hdr[n][0],('count',n,len(files[n]))
    b=base64.b64decode(''.join(files[n]))
    assert hashlib.sha256(b).hexdigest()[:16]==hdr[n][1],('sha',n)
    files[n]=b
print('images ok',{n:len(b) for n,b in files.items()})
import math, glob, os
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
BGC=(14,17,22); GOLD=(212,175,55); GREEN=(72,176,112); RED=(235,90,90); ORANGE=(255,165,0); WHITE=(235,238,242); GREY=(150,158,168); CARD=(26,31,40)
def _fp():
    c=['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']+glob.glob('/usr/**/DejaVuSans-Bold.ttf',recursive=True)
    for p in c:
        if os.path.exists(p): return p
    import subprocess,sys; subprocess.run([sys.executable,'-m','pip','install','-q','matplotlib'])
    import matplotlib; return os.path.join(matplotlib.get_data_path(),'fonts/ttf/DejaVuSans-Bold.ttf')
FP=_fp(); _fc={}
def F(sz):
    if sz not in _fc: _fc[sz]=ImageFont.truetype(FP,sz)
    return _fc[sz]
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def seg(t,a,b): return ease((t-a)/(b-a)) if b>a else 1.0
def tw(d,s,f): b=d.textbbox((0,0),s,font=f); return b[2]-b[0]
def text_c(d,xy,s,f,fill): 
    b=d.textbbox((0,0),s,font=f); d.text((xy[0]-(b[2]-b[0])/2-b[0],xy[1]-(b[3]-b[1])/2-b[1]),s,font=f,fill=fill)
def pill(ov,x0,y0,x1,y1,fill,txt,f,tc=(10,12,16),a=255):
    d=ImageDraw.Draw(ov); d.rounded_rectangle((x0,y0,x1,y1),radius=(y1-y0)//2,fill=fill+(a,)); text_c(d,((x0+x1)/2,(y1+y0)/2),txt,f,tc+(a,))
def pill_auto(ov,xr,yc,fill,txt,f,tc=(10,12,16),a=255,h=40,pad=22,align='right'):
    d=ImageDraw.Draw(ov); w=tw(d,txt,f)+2*pad
    x0=xr-w if align=='right' else xr
    pill(ov,x0,yc-h//2,x0+w,yc+h//2,fill,txt,f,tc,a); return x0,x0+w
class Chart:
    def __init__(s,im,xr,yr,x0,y0,width):
        s.xr,s.yr=xr,yr; s.sc=width/(xr[1]-xr[0]); s.x0,s.y0=x0,y0
        c=im.crop((xr[0],yr[0],xr[1],yr[1])); s.w=int(width); s.h=int(round((yr[1]-yr[0])*s.sc))
        s.img=c.resize((s.w,s.h),Image.LANCZOS).convert('RGBA')
    def px(s,cx): return (cx-s.xr[0])*s.sc
    def py(s,cy): return (cy-s.yr[0])*s.sc
    def new(s): return Image.new('RGBA',(s.w,s.h),(0,0,0,0))
    def paste(s,canvas,ov,alpha=1.0):
        im=Image.alpha_composite(s.img,ov).convert('RGB')
        if alpha<1: im=Image.blend(Image.new('RGB',im.size,BGC),im,alpha)
        canvas.paste(im,(s.x0,s.y0))
def hline(ov,y,x0,x1,col,wd=4,a=255,dash=0):
    d=ImageDraw.Draw(ov)
    if not dash: d.line((x0,y,x1,y),fill=col+(a,),width=wd)
    else:
        x=x0
        while x<x1: d.line((x,y,min(x+dash,x1),y),fill=col+(a,),width=wd); x+=dash*2
def zone(ov,x0,y0,x1,y1,col,p):
    d=ImageDraw.Draw(ov); xe=x0+(x1-x0)*p
    d.rectangle((x0,y0,xe,y1),fill=col+(70,),outline=col+(255,),width=3)
def base(t,gt,gd,tag=True):
    im=Image.new('RGB',(W,H),BGC); d=ImageDraw.Draw(im)
    d.rounded_rectangle((40,48,430,100),radius=26,fill=CARD); text_c(d,(235,74),'XAUUSD  .  4H / 15M / 5M',F(24),GOLD)
    d.rectangle((0,0,W,8),fill=(30,35,44)); d.rectangle((0,0,int(W*gt/gd),8),fill=GOLD)
    return im,d
def card(d,x0,y0,x1,y1,txt,col,f=F(34),tc=WHITE):
    d.rounded_rectangle((x0,y0,x1,y1),radius=22,fill=CARD,outline=col,width=3); text_c(d,((x0+x1)/2,(y0+y1)/2),txt,f,tc)
def wrap_center(d,lines,cy,f,col,gap=12):
    hh=[d.textbbox((0,0),l,font=f)[3]+gap for l in lines]; y=cy-sum(hh)/2
    for l,h in zip(lines,hh): text_c(d,(W/2,y+h/2),l,f,col); y+=h
def build_scenes(IM,CFG):
    S={}
    C=CFG; DR=C.get('dir','buy'); DC=GREEN if DR=='buy' else RED; DN=DR.upper()
    T=lambda k,d: C.get('txt',{}).get(k,d)
    cal=C['cal']
    def Y(k,p): pr,yr,pp=cal[k]; return yr+(pr-p)*pp
    fmt=lambda p:f"{int(round(p)):,}"
    z15=C.get('z15',[[560,1241],[0,300]]); z5=C.get('z5',[[520,1265],[90,480]])
    c15f=Chart(IM['15m'],(0,1241),(0,677),40,560,1000)
    c4=Chart(IM['4h'],(0,1100),(0,560),40,560,1000)
    c15z=Chart(IM['15m'],tuple(z15[0]),tuple(z15[1]),40,560,1000)
    c5z=Chart(IM['5m'],tuple(z5[0]),tuple(z5[1]),40,560,1000)
    H_=C['hook']; T4=C['t4']; A15=C['a15']; A5=C['a5']; TP1,TP2=C['tp']
    def s1(t,d,gt,gd):
        im,dr=base(t,gt,gd)
        a=seg(t,0,0.35)
        wrap_center(dr,[T('h1','GOLD RAN'),T('h2',f"{H_['pts']} POINTS")],250,F(110),GOLD,10)
        text_c(dr,(W/2,420),T('h3',"DON'T CHASE IT"),F(54),WHITE)
        ov=c15f.new(); u=seg(t,0.5,2.6)
        lx,ly=c15f.px(H_['low_xy'][0]),c15f.py(H_['low_xy'][1]); hx,hy=c15f.px(H_['high_xy'][0]),c15f.py(H_['high_xy'][1])
        cx,cy=lx+(hx-lx)*u,ly+(hy-ly)*u
        od=ImageDraw.Draw(ov); od.line((lx,ly,cx,cy),fill=GREEN+(255,),width=7)
        od.ellipse((lx-12,ly-12,lx+12,ly+12),outline=GREEN+(255,),width=5)
        if u>0.98: od.ellipse((hx-14,hy-14,hx+14,hy+14),outline=GOLD+(255,),width=5)
        c15f.paste(im,ov,a)
        lo_a=seg(t,0.6,1.0); hi_a=seg(t,2.3,2.8)
        if lo_a>0:
            ov2=Image.new('RGBA',(W,H),(0,0,0,0)); pill_auto(ov2,40+lx+30,560+ly+34,GREEN,'LOW '+fmt(H_['low']),F(26),a=int(255*lo_a),align='left'); im.paste(Image.alpha_composite(im.convert('RGBA'),ov2).convert('RGB'))
        if hi_a>0:
            ov2=Image.new('RGBA',(W,H),(0,0,0,0)); pill_auto(ov2,40+hx-30,560+hy+60,GOLD,'HIGH '+fmt(H_['high']),F(26),a=int(255*hi_a),align='right'); im.paste(Image.alpha_composite(im.convert('RGBA'),ov2).convert('RGB'))
        d2=ImageDraw.Draw(im)
        text_c(d2,(W/2,1340),'15M',F(40),GREY)
        card(d2,90,1450,990,1560,T('c1','Price is stretched. Wait for an area.'),GOLD,F(36))
        text_c(d2,(W/2,1840),'Example setup, not a signal',F(28),GREY)
        return im
    S[1]=(s1,4.0)
    def s2(t,d,gt,gd):
        im,dr=base(t,gt,gd)
        text_c(dr,(W/2,200),'4H TREND',F(86),GOLD)
        text_c(dr,(W/2,300),T('t4sub',f"Broke {fmt(T4['brk'])}, pulled back from the high"),F(38),WHITE)
        ov=c4.new(); od=ImageDraw.Draw(ov)
        yb=c4.py(Y('4h',T4['brk'])); ya=c4.py(Y('4h',T4['res']))
        hline(ov,yb,0,c4.w,(41,98,255),5,int(255*seg(t,0.4,1.0)))
        a2=seg(t,3.5,4.6); od.rectangle((c4.px(650),ya-14,c4.w,ya+14),fill=ORANGE+(int(80*a2),),outline=ORANGE+(int(255*a2),),width=2)
        a1=seg(t,1.2,2.0); r=int(36+30*(1-a1))
        bx,by=c4.px(T4['circ_xy'][0]),c4.py(T4['circ_xy'][1])
        od.ellipse((bx-r,by-r*1.4,bx+r,by+r*1.4),outline=GOLD+(int(255*a1),),width=6)
        c4.paste(im,ov)
        ov2=Image.new('RGBA',(W,H),(0,0,0,0))
        if t>1.0: pill_auto(ov2,40+c4.w-30,560+yb-28,(41,98,255),T('p_brk','BROKE '+fmt(T4['brk'])),F(28),tc=WHITE,a=int(255*seg(t,1.0,1.6)))
        if t>3.5: pill_auto(ov2,40+c4.w-30,560+ya-34,ORANGE,'RESISTANCE '+fmt(T4['res']),F(28),a=int(255*seg(t,3.5,4.1)))
        im.paste(Image.alpha_composite(im.convert('RGBA'),ov2).convert('RGB'))
        if t>2.6:
            a3=seg(t,2.6,3.3); ov3=Image.new('RGBA',(W,H),(0,0,0,0)); pill_auto(ov3,800,560+c4.py(T4.get('pb_y',205)),GOLD,T('p_pb','PULLBACK'),F(28),a=int(255*a3),align='left'); im.paste(Image.alpha_composite(im.convert('RGBA'),ov3).convert('RGB'))
        d2=ImageDraw.Draw(im)
        a4=seg(t,5.2,6.0)
        if a4>0:
            col=lambda c:tuple(int(BGC[i]+(c[i]-BGC[i])*a4) for i in range(3))
            bc=lambda s:RED if s.upper()=='BEARISH' else GREEN
            card(d2,60,1200,520,1320,'WEEKLY: '+C['bias'][0].upper(),col(bc(C['bias'][0])),F(32),col(WHITE))
            card(d2,560,1200,1020,1320,'DAILY: '+C['bias'][1].upper(),col(bc(C['bias'][1])),F(32),col(WHITE))
        a5=seg(t,7.2,8.0)
        if a5>0:
            col=lambda c:tuple(int(BGC[i]+(c[i]-BGC[i])*a5) for i in range(3))
            card(d2,60,1370,1020,1490,T('c2','So this '+DR+' is a pullback only'),col(GOLD),F(38),col(WHITE))
        text_c(d2,(W/2,1840),'Example setup, not a signal',F(28),GREY)
        return im
    S[2]=(s2,11.0)
    def lines(ch,ov,k,t,t1,t2):
        ty1,ty2=ch.py(Y(k,TP1)),ch.py(Y(k,TP2))
        a1=seg(t,*t1); a2=seg(t,*t2)
        hline(ov,ty1,0,ch.w,DC,5,int(255*a1)); hline(ov,ty2,0,ch.w,DC,5,int(255*a2))
        return ty1,ty2,a1,a2
    def tps(ov2,ch,ty1,ty2,a1,a2):
        X,Y_=ch.x0,ch.y0
        if a1>0: pill_auto(ov2,X+ch.w-20,Y_+ty1-30,DC,'TP1  '+fmt(TP1),F(28),a=int(255*a1))
        if a2>0: pill_auto(ov2,X+ch.w-20,Y_+ty2-30,DC,'TP2  '+fmt(TP2),F(28),a=int(255*a2))
    def s3(t,d,gt,gd):
        im,dr=base(t,gt,gd)
        text_c(dr,(W/2,190),f'15M ENTRY AREA',F(80),DC)
        text_c(dr,(W/2,290),T('s3sub',DR.capitalize()+' area at the key level'),F(38),WHITE)
        ch=c15z; ov=ch.new(); od=ImageDraw.Draw(ov)
        yA,yB=ch.py(Y('15m',A15['hi'])),ch.py(Y('15m',A15['lo'])); x0=ch.px(A15['x0'])
        zone(ov,x0,yA,ch.w-2,yB,DC,seg(t,0.8,1.8))
        ty1,ty2,a1,a2=lines(ch,ov,'15m',t,(3.6,4.4),(4.8,5.6))
        nx,ny=ch.px(A15['now_x']),ch.py(Y('15m',A15['now']))
        an=seg(t,6.2,6.8)
        if an>0: od.ellipse((nx-20,ny-20,nx+20,ny+20),outline=GOLD+(int(255*an),),width=5)
        ch.paste(im,ov)
        ov2=Image.new('RGBA',(W,H),(0,0,0,0)); X,Y_=ch.x0,ch.y0
        yl=max(yA,yB)
        if t>1.2: pill_auto(ov2,X+x0+10,Y_+yl+46,DC,f"{DN} AREA {fmt(A15['lo'])} - {fmt(A15['hi'])}",F(28),a=int(255*seg(t,1.2,1.8)),align='left')
        tps(ov2,ch,ty1,ty2,a1,a2)
        if an>0: pill_auto(ov2,X+nx-60,Y_+yl+46,GOLD,'NOW '+fmt(A15['now']),F(28),a=int(255*an),h=40,align='left')
        im.paste(Image.alpha_composite(im.convert('RGBA'),ov2).convert('RGB'))
        d2=ImageDraw.Draw(im)
        a3=seg(t,7.0,7.8)
        if a3>0:
            col=lambda c:tuple(int(BGC[i]+(c[i]-BGC[i])*a3) for i in range(3))
            card(d2,60,1240,1020,1360,T('c3a','Price is near the area'),col(GOLD),F(38),col(WHITE))
            card(d2,60,1390,1020,1510,T('c3b','Wait for it to come back. No chasing.'),col(DC),F(34),col(WHITE))
        text_c(d2,(W/2,1840),'Example setup, not a signal',F(28),GREY)
        return im
    S[3]=(s3,9.0)
    def s4(t,d,gt,gd):
        im,dr=base(t,gt,gd)
        text_c(dr,(W/2,190),'5M ENTRY AREA',F(80),DC)
        text_c(dr,(W/2,290),T('s4sub','Tighter area, same targets'),F(38),WHITE)
        ch=c5z; ov=ch.new()
        yA,yB=ch.py(Y('5m',A5['hi'])),ch.py(Y('5m',A5['lo'])); x0=ch.px(A5['x0'])
        zone(ov,x0,yA,ch.w-2,yB,DC,seg(t,0.8,1.8))
        ty1,ty2,a1,a2=lines(ch,ov,'5m',t,(3.2,4.0),(4.2,5.0))
        ch.paste(im,ov)
        ov2=Image.new('RGBA',(W,H),(0,0,0,0)); X,Y_=ch.x0,ch.y0
        if t>1.2: pill_auto(ov2,X+ch.w-20,Y_+max(yA,yB)+44,DC,f"AREA {fmt(A5['lo'])} - {fmt(A5['hi'])}",F(28),a=int(255*seg(t,1.2,1.8)))
        tps(ov2,ch,ty1,ty2,a1,a2)
        im.paste(Image.alpha_composite(im.convert('RGBA'),ov2).convert('RGB'))
        d2=ImageDraw.Draw(im)
        a3=seg(t,5.4,6.2)
        if a3>0:
            col=lambda c:tuple(int(BGC[i]+(c[i]-BGC[i])*a3) for i in range(3))
            card(d2,60,1240,1020,1360,T('c4a','Inside the 15M area'),col(DC),F(38),col(WHITE))
            card(d2,60,1390,1020,1510,T('c4b','Targets: next SNR levels'),col(GOLD),F(36),col(WHITE))
        text_c(d2,(W/2,1840),'Example setup, not a signal',F(28),GREY)
        return im
    S[4]=(s4,7.0)
    AB=C.get('ab',['Buy the bounce','Wait for a deeper pullback'])
    def s5(t,d,gt,gd):
        im,dr=base(t,gt,gd)
        text_c(dr,(W/2,300),'YOUR CALL?',F(110),GOLD)
        a1=seg(t,0.5,1.2); a2=seg(t,1.4,2.1); a3=seg(t,2.6,3.2)
        col=lambda c,a:tuple(int(BGC[i]+(c[i]-BGC[i])*a) for i in range(3))
        card(dr,70,520,1010,720,'A   '+AB[0],col(GREEN,a1),F(54),col(WHITE,a1))
        card(dr,70,780,1010,980,'B   '+AB[1],col(GOLD,a2),F(48),col(WHITE,a2))
        text_c(dr,(W/2,1140),'COMMENT  A  OR  B',F(70),col(WHITE,a3))
        text_c(dr,(W/2,1260),'Send this to a trader learning gold',F(36),col(GREY,a3))
        a4=seg(t,3.6,4.2)
        text_c(dr,(W/2,1720),'Educational only, not financial advice.',F(30),col(GREY,a4))
        text_c(dr,(W/2,1770),'Trading involves substantial risk of loss.',F(30),col(GREY,a4))
        text_c(dr,(W/2,1850),'@greenred.xau',F(34),col(GOLD,a4))
        return im
    S[5]=(s5,7.0)
    return S

IM={n:Image.open(io.BytesIO(b)).convert('RGB') for n,b in files.items()}
S=build_scenes(IM,CFG)
TX=CFG['tx']
MIN=CFG.get('min',[4.0,9.0,9.0,6.0,7.0]); DES=[4.0,11.0,9.0,7.0,7.0]
VID=CFG.get('voice','nPczCjzI2devNBz1zQrb')
def find(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=='s3url' and isinstance(v,str): return v
            r=find(v)
            if r: return r
    elif isinstance(o,list):
        for v in o:
            r=find(v)
            if r: return r
def tts(i):
    for a in range(3):
        r,e=run_composio_tool('ELEVENLABS_TEXT_TO_SPEECH',{'voice_id':VID,'text':TX[i],'voice_settings':{'similarity_boost':0.75,'stability':0.5,'style':0}})
        u=None if e else find(r)
        if u:
            p=f'/home/user/vo{i}.mp3'; os.makedirs('/home/user',exist_ok=True); urllib.request.urlretrieve(u,p); return p
        time.sleep(2)
    raise SystemExit('tts failed '+str(i)+' '+str(e))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=3) as ex: VO=list(ex.map(tts,range(5)))
def dur(p):
    e=subprocess.run([FF,'-i',p],capture_output=True,text=True).stderr
    m=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',e); return int(m[1])*3600+int(m[2])*60+float(m[3])
CL=[dur(p) for p in VO]; DUR=[max(MIN[i],0.2+CL[i]+0.35) for i in range(5)]
TOT=sum(DUR); ST=[sum(DUR[:i]) for i in range(5)]
print('clips',[round(c,2) for c in CL],'scenes',[round(d,2) for d in DUR],'total',round(TOT,2),'elapsed',round(time.time()-t0))
assert TOT<=45.0,'too long (max 45 s): shorten the voiceover lines'
OUT='/home/user/reel.mp4'
fc=';'.join(f'[{i+1}:a]adelay={int((ST[i]+0.2)*1000)}|{int((ST[i]+0.2)*1000)}[a{i}]' for i in range(5))+';'+''.join(f'[a{i}]' for i in range(5))+'amix=inputs=5:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,apad[aout]'
cmd=[FF,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-']
for p in VO: cmd+=['-i',p]
cmd+=['-filter_complex',fc,'-map','0:v','-map','[aout]','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','21','-c:a','aac','-b:a','128k','-ar','44100','-t',f'{TOT:.3f}','-movflags','+faststart',OUT]
pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
N=int(round(TOT*FPS))
for k in range(N):
    gt=k/FPS; i=max(j for j in range(5) if ST[j]<=gt+1e-9); tl=gt-ST[i]
    fr=S[i+1][0](tl*DES[i]/DUR[i],DES[i],gt,TOT)
    f=1.0
    if i>0: f=min(f,tl/0.2)
    if i<4: f=min(f,(DUR[i]-tl)/0.2)
    f=max(0.0,min(1.0,f))
    if f<1: fr=Image.blend(Image.new('RGB',(W,H),BGC),fr,f)
    pr.stdin.write(fr.tobytes())
pr.stdin.close(); pr.wait()
print('render done',round(time.time()-t0),'s rc',pr.returncode)
e=subprocess.run([FF,'-i',OUT],capture_output=True,text=True).stderr
print([l.strip() for l in e.split('\n') if 'Duration' in l or 'Stream' in l])
for i in range(5):
    v=subprocess.run([FF,'-ss',f'{ST[i]:.2f}','-t',f'{DUR[i]:.2f}','-i',OUT,'-af','volumedetect','-vn','-f','null','-'],capture_output=True,text=True).stderr
    m=re.search(r'mean_volume: (-?[\d.]+) dB',v); print('scene',i+1,'mean dB',m[1] if m else None)
print('size',os.path.getsize(OUT))
res,err=upload_local_file(OUT)
print('upload',err,json.dumps(res)[:600])
print('chars',sum(len(t) for t in TX),'est cost USD',round(sum(len(t) for t in TX)*0.00008,3))
