import subprocess, json, numpy as np, cv2, sys
S='/tmp/claude-0/s/317227149756/scratchpad'
casc=cv2.CascadeClassifier(f'{S}/haar/haarcascade_frontalface_default.xml')
out={}
for a,b,name in [(216.0,278.0,'howto'),(334.0,353.87,'close')]:
    p=subprocess.Popen(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',f'{S}/src/v.mp4','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
    n=0; recs=[]
    while True:
        buf=p.stdout.read(1920*1080)
        if len(buf)<1920*1080: break
        g=np.frombuffer(buf,np.uint8).reshape(1080,1920)
        t=round(a+n/30,4); n+=1
        r={'t':t}
        # screenshot bounds
        m=g>10
        colf=m[60:1060].mean(0)
        on=colf>0.3
        runs=[];s=None
        for x in range(1920):
            if on[x] and s is None: s=x
            if (not on[x]) and s is not None:
                if x-s>40: runs.append([s,x])
                s=None
        if s is not None: runs.append([s,1920])
        r['runs']=runs
        sr=[q for q in runs if q[0]>560 and q[1]-q[0]>250]
        if sr:
            x0,x1=sr[-1]
            rowf=m[:,x0:x1].mean(1); ys=np.where(rowf>0.5)[0]
            r['shot']=[int(x0),int(ys.min()) if len(ys) else 0,int(x1),int(ys.max())+1 if len(ys) else 1080]
        # face
        reg = g[:, :900] if name=='howto' else g
        sm=cv2.resize(reg,(reg.shape[1]//2,540))
        fs=casc.detectMultiScale(sm,1.1,5,minSize=(30,30))
        if len(fs):
            x,y,w,h=max(fs,key=lambda f:f[2]*f[3])
            r['face']=[int(x*2+w),int(y*2+h),int(w*2)]  # cx,cy,size
        recs.append(r)
    out[name]=recs
    print(name,len(recs),sum('face' in r for r in recs))
json.dump(out,open(f'{S}/build/track.json','w'))
