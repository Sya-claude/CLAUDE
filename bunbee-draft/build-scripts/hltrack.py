import subprocess, json, numpy as np, cv2
S='/tmp/claude-0/s/317227149756/scratchpad'
# id: (ref src time, box, active src interval)
T={'A':(224.5,(1345,384,1680,436),(223.0,229.48)),
   'B':(229.6,(1101,542,1467,665),(229.5,238.45)),
   'C':(245.0,(784,700,1432,852),(244.4,252.5)),
   'D':(252.0,(780,820,1318,898),(252.2,263.9)),
   'E':(266.0,(765,799,1410,913),(263.9,269.3)),
   'F':(266.0,(770,172,1110,792),(268.9,276.0))}
K=0.5
tpl={}
for k,(t,b,_) in T.items():
    g=cv2.cvtColor(cv2.imread(f'{S}/hlref/f_{t}.png'),cv2.COLOR_BGR2GRAY)
    g=cv2.resize(g,(960,540),interpolation=cv2.INTER_AREA)
    x0,y0,x1,y1=[int(round(v*K)) for v in b]
    full=g[y0:y1,x0:x1]; h=y1-y0
    parts=[(full,0)]
    if h>40: parts+= [(g[y0:y0+h//2,x0:x1],0),(g[y1-h//2:y1,x0:x1],h-h//2)]
    tpl[k]=(parts,(x1-x0,y1-y0))
a,b=222.9,276.1
p=subprocess.Popen(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',f'{S}/src/v.mp4','-vf','scale=960:540:flags=area','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
out={k:[] for k in T}; n=0
while True:
    buf=p.stdout.read(960*540)
    if len(buf)<960*540: break
    g=np.frombuffer(buf,np.uint8).reshape(540,960); t=round(a+n/30,4); n+=1
    for k,(rt,box,(i0,i1)) in T.items():
        if not (i0-0.2<=t<=i1+0.2): continue
        parts,(tw,th)=tpl[k]; best=None
        for pi,(tp,dy) in enumerate(parts):
            r=cv2.matchTemplate(g[:,300:],tp,cv2.TM_CCOEFF_NORMED)
            _,sc,_,loc=cv2.minMaxLoc(r)
            sc-= 0.04*(pi>0)
            if best is None or sc>best[0]: best=(sc,loc[0]+300,loc[1]-dy)
        sc,x,y=best
        out[k].append([t,round(float(sc),3),[x/K,y/K,(x+tw)/K,(y+th)/K]])
json.dump({'targets':{k:[v[0],v[1],v[2]] for k,v in T.items()},'track':out},open(f'{S}/build/hltrack.json','w'))
for k in out:
    sc=[r[1] for r in out[k]]
    print(k,len(sc),'min',min(sc),'low<0.7',sum(s<0.7 for s in sc))
