import json
S='/tmp/claude-0/s/317227149756/scratchpad/build'
sil=[tuple(map(float,l.split())) for l in open(f'{S}/sil.txt')]
DUR=353.87
remove=[(88.55,93.37),(276.80,277.72)]
special={62.67:1.2,336.36:0.9,98.33:0.6}
for s,e in sil:
    if s>352.2: continue   # keep the tail after the last line (social list)
    L=e-s
    C=0.7 if s<64 else 0.38
    for k,v in special.items():
        if abs(s-k)<0.1: C=v
    if L>C:
        a,b=s+C*0.45,e-C*0.55
        if not any(a<r1 and b>r0 for r0,r1 in remove): remove.append((a,b))
remove.sort()
# merge overlapping
m=[]
for r in remove:
    if m and r[0]<=m[-1][1]: m[-1]=(m[-1][0],max(m[-1][1],r[1]))
    else: m.append(r)
keep=[];t=0.0
for r0,r1 in m:
    if r0>t: keep.append((round(t,3),round(r0,3)))
    t=r1
if t<DUR: keep.append((t,DUR))
out=0;segs=[]
for a,b in keep:
    segs.append({'src_in':a,'src_out':b,'out_in':round(out,3)}); out+=b-a
json.dump({'segs':segs,'len':out},open(f'{S}/edl.json','w'),indent=0)
print(len(segs),'segments, length',round(out,2))
