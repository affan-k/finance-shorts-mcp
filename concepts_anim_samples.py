import cairocffi as cairo, math, subprocess, sys, random
sys.path.insert(0,"/home/claude/yt/concepts"); 
W,H,FPS=1920,1080,30
def ease(t): t=max(0,min(1,t)); return 1-(1-t)**3
def back(t):
    t=max(0,min(1,t)); s=1.70158; t-=1; return t*t*((s+1)*t+s)+1
def rr(c,x,y,w,h,r):
    c.new_sub_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2)
    c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()
def rgb(c,h,a=1): c.set_source_rgba(*[int(h[i:i+2],16)/255 for i in (1,3,5)],a)
def text(c,s,x,y,size,col,font="Poppins",bold=True,a=1,center=True):
    c.new_path(); c.select_font_face(font,0,1 if bold else 0); c.set_font_size(size); rgb(c,col,a)
    e=c.text_extents(s); c.move_to(x-(e[2]/2+e[0] if center else 0),y); c.show_text(s); c.new_path(); return e[2]
def pop(c,x,y,t,fn):
    s=back(t)
    if s<=0.001: return
    c.save(); c.translate(x,y); c.scale(s,s); fn(); c.restore()

# ---------- A: cartoon ----------
def person(c,x,y,s,shirt,t,skin="#E8B48A",hair="#2B1B12",mood="happy",wave=0,blink_off=0):
    y+=math.sin(t*4+blink_off)*4*s
    rgb(c,"#000000",0.12); c.save(); c.translate(x,y+285*s); c.scale(1,0.25); c.arc(0,0,90*s,0,7); c.fill(); c.restore()
    rgb(c,"#2F3A56"); rr(c,x-45*s,y+120*s,38*s,150*s,16*s); c.fill(); rr(c,x+7*s,y+120*s,38*s,150*s,16*s); c.fill()
    rgb(c,"#222222"); rr(c,x-55*s,y+258*s,55*s,22*s,10*s); c.fill(); rr(c,x+3*s,y+258*s,55*s,22*s,10*s); c.fill()
    rgb(c,shirt); rr(c,x-70*s,y-30*s,140*s,170*s,45*s); c.fill()
    c.set_line_width(30*s); c.set_line_cap(1)
    if wave>0:
        ang=-1.0+math.sin(t*10)*0.35*wave
        hx,hy=x+60*s+math.cos(ang)*95*s, y+math.sin(ang)*95*s
        rgb(c,shirt); c.move_to(x+60*s,y); c.line_to(hx,hy); c.stroke(); rgb(c,skin); c.arc(hx,hy,18*s,0,7); c.fill()
    else:
        rgb(c,shirt); c.move_to(x+60*s,y); c.line_to(x+80*s,y+100*s); c.stroke(); rgb(c,skin); c.arc(x+82*s,y+110*s,17*s,0,7); c.fill()
    rgb(c,shirt); c.move_to(x-60*s,y); c.line_to(x-80*s,y+100*s); c.stroke(); rgb(c,skin); c.arc(x-82*s,y+110*s,17*s,0,7); c.fill()
    rgb(c,skin); rr(c,x-18*s,y-60*s,36*s,40*s,10*s); c.fill(); c.arc(x,y-120*s,75*s,0,7); c.fill()
    rgb(c,hair); c.arc(x,y-140*s,72*s,math.pi,2*math.pi); c.fill(); rr(c,x-72*s,y-160*s,144*s,40*s,20*s); c.fill()
    blink=((t+blink_off)%3.1)<0.12
    rgb(c,"#1a1a1a")
    if blink:
        c.set_line_width(5*s); c.move_to(x-33*s,y-115*s); c.line_to(x-17*s,y-115*s); c.move_to(x+17*s,y-115*s); c.line_to(x+33*s,y-115*s); c.stroke()
    else:
        c.arc(x-25*s,y-115*s,8*s,0,7); c.fill(); c.arc(x+25*s,y-115*s,8*s,0,7); c.fill()
    c.set_line_width(6*s); c.new_path()
    if mood=="happy": c.arc(x,y-95*s,28*s,0.15*math.pi,0.85*math.pi); c.stroke()
    else:
        c.arc(x,y-60*s,28*s,1.2*math.pi,1.8*math.pi); c.stroke(); rgb(c,"#6EC1FF"); c.arc(x+40*s,y-95*s+((t*60)%30),8*s,0,7); c.fill()
    rgb(c,"#F07070",0.35); c.arc(x-45*s,y-90*s,12*s,0,7); c.fill(); c.arc(x+45*s,y-90*s,12*s,0,7); c.fill()
def coin(c,x,y,r):
    rgb(c,"#E0A100"); c.arc(x,y+5,r,0,7); c.fill(); rgb(c,"#FFC83D"); c.arc(x,y,r,0,7); c.fill()
    text(c,"₹",x,y+r*0.38,r*1.1,"#B37A00")
def bag(c,x,y,col):
    rgb(c,col); rr(c,x-45,y-50,90,100,12); c.fill(); c.set_line_width(7); rgb(c,"#333333"); c.new_path(); c.arc(x,y-50,24,math.pi,2*math.pi); c.stroke()
def tag(c,x,y,s,col,a=1):
    c.select_font_face("Poppins",0,1); c.set_font_size(40); w=c.text_extents(s)[2]
    rgb(c,"#FFFFFF",a); rr(c,x-w/2-36,y-58,w+72,86,40); c.fill(); text(c,s,x,y,40,col,a=a)
def frame_A(c,t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,0.80,0.92,1); g.add_color_stop_rgb(1,0.95,0.98,1); c.set_source(g); c.paint()
    for i,(cx,cy) in enumerate([(300,150),(1400,110),(900,200)]):
        x=(cx+t*20*(i+1))%(W+300)-150; rgb(c,"#FFFFFF",0.9)
        for dx,dy,r in [(0,0,45),(45,10,38),(-45,12,35),(20,-25,35)]: c.arc(x+dx,cy+dy,r,0,7); c.fill()
    for bx,bh in [(80,300),(260,420),(1520,360),(1700,260)]:
        rgb(c,"#C9D9EE"); c.rectangle(bx,820-bh,160,bh); c.fill()
        rgb(c,"#E8F0FA")
        for wy in range(int(820-bh)+30,800,60):
            for wx in (bx+25,bx+95): c.rectangle(wx,wy,40,30); c.fill()
    rgb(c,"#9ED47A"); c.rectangle(0,820,W,260); c.fill()
    rx=-300+(560+300)*ease(t/1.0); ox=W+300-(W+300-1360)*ease((t-0.3)/1.0)
    # labels
    pop(c,560,170,(t-2.3)/0.4,lambda:text(c,"AGE 25",0,0,64,"#1F2A44"))
    pop(c,1360,170,(t-2.5)/0.4,lambda:text(c,"AGE 25",0,0,64,"#1F2A44"))
    if t<4.9: pop(c,960,470,min((t-3.0)/0.4,(4.9-t)/0.3),lambda:tag(c,0,0,"₹40,000 salary each","#1F2A44"))
    if t>3.0 and t<4.6: pass
    # coins into stack
    if t>4.8:
        n=min(8,int((t-4.8)/0.33)+1)
        for i in range(n):
            ft=(t-4.8-i*0.33)/0.35; yy=820-30-i*30; y0=-80
            coin(c,740,y0+(yy-y0)*min(1,ease(ft)) if ft<1 else yy,34)
    happy="happy"
    person(c,rx,560,1.25,"#3B82F6",t,wave=1 if 4.6<t<8 else 0)
    rohit_mood="sad" if t>9.3 else "happy"
    person(c,ox,560,1.25,"#EF4444",t,mood=rohit_mood,hair="#3A2A1A",blink_off=1.3)
    if t>4.6: pop(c,560,290,(t-4.6)/0.4,lambda:tag(c,0,0,"Invests ₹5,000/month","#16A34A"))
    if t>8.2: pop(c,1360,290,(t-8.2)/0.4,lambda:tag(c,0,0,"Spends it all","#DC2626"))
    for i,(bx,by,col) in enumerate([(1180,780,"#F59E0B"),(1540,790,"#8B5CF6"),(1220,650,"#EC4899"),(1500,660,"#10B981")]):
        if t>8.4+i*0.18: pop(c,bx,by,(t-8.4-i*0.18)/0.3,lambda col=col:bag(c,0,0,col))
    if t>9.9:
        k=ease((t-9.9)/0.5); y=1180-(1180-985)*k
        rgb(c,"#1F2A44"); rr(c,460,y-70,1000,110,30); c.fill(); text(c,"Who's richer at 50?",960,y+5,58,"#FFFFFF")
        qa=back((t-10.4)/0.5); 
        if qa>0: c.save(); c.translate(960,520); c.scale(qa,qa); c.rotate(math.sin(t*6)*0.08); text(c,"?",0,60,220,"#F59E0B"); c.restore()

# ---------- B: motion graphics ----------
def frame_B(c,t):
    rgb(c,"#0B1020"); c.paint()
    off=(t*40)%80
    for i in range(-1,W//80+2): rgb(c,"#FFFFFF",0.035); c.rectangle(i*80+off,0,1,H); c.fill()
    for j in range(0,H//80+2): rgb(c,"#FFFFFF",0.035); c.rectangle(0,j*80,W,1); c.fill()
    sx=sy=0
    if 6.7<t<7.1: sx=random.uniform(-10,10); sy=random.uniform(-10,10)
    c.save(); c.translate(sx,sy)
    a=ease((t-0.3)/0.5); text(c,"YOUR SAVINGS ACCOUNT",960,230+30*(1-a),62,"#94A3B8",a=a)
    v=2.5*ease((t-0.6)/1.6)
    if t>0.6:
        s=1+0.25*max(0,1-abs(t-2.2)/0.25)
        c.save(); c.translate(580,540); c.scale(s,s); text(c,f"{v:.1f}%",0,0,250,"#F87171"); c.restore()
        text(c,"a year",580,620,48,"#F87171",a=ease((t-2.2)/0.4))
    if t>4.3:
        k=ease((t-4.3)/0.4); text(c,"vs",960,500,80,"#64748B",a=k)
        c.save(); c.translate(1320+300*(1-k),0); text(c,"PRICES",0,520,140,"#FBBF24",a=k); c.restore()
        ak=ease((t-4.8)/0.8)
        if ak>0:
            c.set_line_width(16); rgb(c,"#FBBF24"); c.set_line_cap(1); c.new_path()
            x0,y0=1730,600; x1,y1=1730,600-200*ak
            c.move_to(x0,y0); c.line_to(x1,y1); c.stroke()
            if ak>0.95: c.move_to(x1-34,y1+34); c.line_to(x1,y1); c.line_to(x1+34,y1+34); c.stroke()
    if t>6.7:
        k=ease((t-6.7)/0.9); rgb(c,"#1E293B"); rr(c,460,720,1000,28,14); c.fill()
        rgb(c,"#22D3EE"); rr(c,460,720,1000*k,28,14); c.fill()
        rgb(c,"#F87171"); rr(c,460,720,max(28,380*k),28,14); c.fill()
        text(c,"savings",460,700,30,"#F87171",center=False,a=k); text(c,"prices",1460-90,700,30,"#22D3EE",center=False,a=k)
        s=back((t-6.8)/0.35)
        if s>0: c.save(); c.translate(960,850); c.scale(s,s); text(c,"Your money is LOSING value",0,0,72,"#FFFFFF"); c.restore()
    if t>9.5:
        s=back((t-9.5)/0.4); glow=0.5+0.5*math.sin(t*8)
        c.save(); c.translate(960,960); c.scale(s,s)
        rgb(c,"#22D3EE",0.25*glow); rr(c,-230,-55,460,110,55); c.fill()
        rgb(c,"#22D3EE"); rr(c,-210,-45,420,90,45); c.fill(); text(c,"Here's the fix",0,15,44,"#0B1020"); c.restore()
    c.restore()

# ---------- C: stick comic ----------
def poly_len(pts): return sum(math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1))
def draw_partial(c,strokes,frac):
    total=sum(poly_len(p) for p in strokes); left=total*max(0,min(1,frac))
    for p in strokes:
        if left<=0: break
        c.new_path(); c.move_to(*p[0])
        for i in range(len(p)-1):
            d=math.dist(p[i],p[i+1])
            if left>=d: c.line_to(*p[i+1]); left-=d
            else:
                f=left/d; c.line_to(p[i][0]+(p[i+1][0]-p[i][0])*f,p[i][1]+(p[i+1][1]-p[i][1])*f); left=0; break
        c.stroke()
def circ(x,y,r,a0=0,a1=2*math.pi,n=40): return [(x+r*math.cos(a0+(a1-a0)*i/n),y+r*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
def stick(x,y,face,arms="down"):
    S=[circ(x,y,45),[(x,y+45),(x,y+200)]]
    if arms=="up": S+= [[(x,y+80),(x-70,y+10)],[(x,y+80),(x+70,y+10)]]
    else: S+= [[(x,y+80),(x-60,y+150)],[(x,y+80),(x+60,y+150)]]
    S+= [[(x,y+200),(x-50,y+300)],[(x,y+200),(x+50,y+300)]]
    S+= [circ(x-15,y-8,4),circ(x+15,y-8,4)]
    S+= [circ(x,y+5,20,0.2*math.pi,0.8*math.pi) if face=="h" else circ(x,y+30,20,1.2*math.pi,1.8*math.pi)]
    return S
def frame_C(c,t):
    rgb(c,"#FBF8F0"); c.paint()
    rgb(c,"#000000",0.04)
    for y in range(60,H,48): c.rectangle(0,y,W,2); c.fill()
    c.set_line_width(6); c.set_line_cap(1); c.set_line_join(1)
    panels=[(80,0.3,"Salary day!","#16A34A","h","up"),(700,2.5,"Sale! EMI! Party!","#EA580C","h","down"),(1320,5.2,"Day 20: ₹0 left","#DC2626","s","down")]
    for px,t0,cap,col,face,arms in panels:
        if t<t0: continue
        rgb(c,"#1a1a1a"); draw_partial(c,[[(px,140),(px+520,140),(px+520,840),(px,840),(px,140)]],(t-t0)/0.6)
        cx=px+260; bob=0
        if face=="h" and arms=="up": bob=-abs(math.sin((t-t0)*6))*40
        if face=="s": bob=8
        rgb(c,"#1a1a1a"); draw_partial(c,stick(cx,420+bob,face,arms),(t-t0-0.3)/0.9)
        n=int(max(0,(t-t0-0.5))*22); text(c,cap[:n],cx,250,52,col,"Kalam")
        if face=="h" and arms=="up" and t>t0+1.2:
            for i in range(3):
                yy=300+((t-t0)*120+i*90)%380; xx=cx+[-190,190,-150][i]
                rgb(c,"#86EFAC"); rr(c,xx-35,yy-20,70,40,6); c.fill(); text(c,"₹",xx,yy+13,32,"#166534")
        if arms=="down" and face=="h" and t>t0+1.0:
            for i,(dx,dy,cl) in enumerate([(-170,690,"#F59E0B"),(170,690,"#8B5CF6"),(165,540,"#EC4899")]):
                if t>t0+1.0+i*0.35:
                    k=back((t-t0-1.0-i*0.35)/0.3); c.save(); c.translate(cx+dx,dy); c.scale(k*0.8,k*0.8); bag(c,0,0,cl); c.restore()
        if face=="s" and t>t0+1.2:
            rgb(c,"#60A5FA"); c.arc(cx+30,420+bob+10+((t*50)%40),7,0,7); c.fill()
    if t>7.6:
        s=back((t-7.6)/0.4); c.save(); c.translate(960,965); c.scale(s,s); c.rotate(math.sin(t*5)*0.03); text(c,"Sound familiar?",0,0,84,"#1F2937","Kalam"); c.restore()

def render(name,fn,dur,out):
    n=int(dur*FPS)
    enc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-c:v","libx264","-crf","20","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H)
    for i in range(n):
        c=cairo.Context(s); fn(c,i/FPS); s.flush(); enc.stdin.write(bytes(s.get_data()))
    enc.stdin.close(); enc.wait()
if __name__=="__main__":
    which=sys.argv[1]; dur=float(sys.argv[2]); t=sys.argv[3] if len(sys.argv)>3 else None
    fn={"A":frame_A,"B":frame_B,"C":frame_C}[which]
    if t:
        s=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(s); fn(c,float(t)); s.write_to_png(f"still_{which}_{t}.png")
    else: render(which,fn,dur,f"video_{which}.mp4")
