from analysis_ext import *
from PIL import Image,ImageDraw,ImageFont
root=Path('figures')
root.mkdir(exist_ok=True)
def font(s):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def label(g,x,y,t,s=28,anchor='mm'):
    g.text((x,y),t,font=font(s),fill='black',anchor=anchor)
def graph(filename,series,labels,ticks,unit,ylim=None):
    im=Image.new('RGB',(1800,670),'white')
    g=ImageDraw.Draw(im)
    if ylim:lo,hi=ylim
    else:
        lo=min(min(v) for v in series);hi=max(max(v) for v in series)
        lo,hi=lo-.08*(hi-lo),hi+.08*(hi-lo)
    def ypos(v):return round(550-(v-lo)*438/(hi-lo))
    def xpos(i):return round(170+1540*i/(len(series[0])-1))
    for v in np.linspace(lo,hi,6):
        y=ypos(v)
        g.line((170,y,1710,y),fill='#c7c7c7',width=2)
        label(g,150,y,'%.3f'%v,28,'rm')
    for i,txt in ticks:
        x=xpos(i)
        label(g,x,593,str(txt))
    label(g,960,642,unit,29)
    for j,(v,n,c) in enumerate(zip(series,labels,['#171717','#a04713','#156587'])):
        x=260+j*510
        g.line((x,50,x+90,50),fill=c,width=6)
        label(g,x+110,50,n,30,'lm')
        pts=[(xpos(i),ypos(a)) for i,a in enumerate(v)]
        g.line(pts,fill=c,width=5)
        for x,y in pts[::max(1,len(v)//14)]:
            if j==0:g.ellipse((x-7,y-7,x+7,y+7),fill=c)
            if j==1:g.rectangle((x-7,y-7,x+7,y+7),fill=c)
            if j==2:g.polygon([(x,y-10),(x+9,y+7),(x-9,y+7)],fill=c)
    im.save(root/filename)
def charts():
    k=('ETTh2',720)
    graph('day.png',[saved(k,m)['mse'].reshape(-1,24).mean(1) for m in ['DLinear','AMS','NLinear']],['DLinear','AMS','NLinear'],[(i-1,i) for i in [1,5,10,15,20,25,30]],'预测日序号（每天 24 步）')
    raw=np.loadtxt('data/ETTh1.csv',skiprows=1,delimiter=',',usecols=(7,))[:336]
    def ma(k):
        return np.convolve(np.pad(raw,k//2,mode='edge'),np.ones(k)/k,mode='valid')
    graph('decompose.png',[raw,ma(7),ma(49)],['油温观测值','7 点平均','49 点平均'],[(i-1,i) for i in [1,48,96,144,192,240,288,336]],'训练集起始窗口内的小时序号')
    im=Image.new('RGB',(1800,650),'white')
    g=ImageDraw.Draw(im)
    for j,name in enumerate('HUFL HULL MUFL MULL LUFL LULL OT'.split()):label(g,355+j*211,54,name,32)
    for i,k in enumerate(keys):
        v=saved(k,'AMS')['channel']-saved(k,'DLinear')['channel']
        y=146+115*i
        label(g,120,y,k[0]+' / '+str(k[1]),30)
        for j,a in enumerate(v):
            x=355+211*j
            q=min(1,abs(a)/.035)
            col=(255-int(95*q),255-int(38*q),255-int(13*q)) if a<0 else (255,255-int(59*q),255-int(113*q))
            g.rectangle((x-104,y-54,x+104,y+54),fill=col)
            label(g,x,y,'%+.5f'%a,32)
    label(g,900,600,'蓝色为误差下降，橙色为误差上升。颜色深浅按绝对差值编码，0.035 处饱和。',29)
    im.save(root/'channels.png')
if __name__=='__main__':charts()
