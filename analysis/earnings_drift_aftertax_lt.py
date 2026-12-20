import sys, math
# usage: at2.py "00:end/real/lt 01:..." label   (values in $k, start capital 74k)
bench=[91.50687,84.1,73.4,58.1,71.9,81.4,85.7,97.9,105.0,65.1,83.6,95.0,97.6,112.7,148.1,171.2,172.4,193.1,233.2,220.4,292.6,340.4,435.9,363.6,459.7,587.8,680.4,759.92]
s=sys.argv[1].split(); lab=sys.argv[2]
rows=[];st=74.0
for tok in s:
    y,v=tok.split(':'); e,r,lt=map(float,v.split('/'))
    rows.append((2000+int(y),st,e,r-lt,lt)); st=e
eq=1;cs=0;cl=0;out=[]
for y,a,e,stg,ltg in rows:
    ret=e/a-1
    # net within category with carryforward, then cross-net
    stn=stg-cs; ltn=ltg-cl; cs=cl=0
    if stn<0 and ltn>0: ltn+=stn; stn=0
    if ltn<0 and stn>0: stn+=ltn; ltn=0
    if stn<0: cs=-stn; stn=0
    if ltn<0: cl=-ltn; ltn=0
    tax=0.35*stn+0.214*ltn
    eq*=1+ret-tax/a; out.append((y,ret,ret-tax/a))
pre=(rows[-1][2]/74)**(1/26.75)-1; at=eq**(1/26.75)-1
lt_share=sum(r[4] for r in rows)/max(1e-9,sum(r[3]+r[4] for r in rows))
def half(lo,hi):
    a=b=c=1;n=0
    for i,(y,r,ra) in enumerate(out):
        if lo<=y<=hi: a*=1+r;b*=1+ra;c*=bench[i+1]/bench[i];n+=1
    n=n-0.25 if hi==2026 else n
    return f"{(a**(1/n)-1)*100:.1f}/{(b**(1/n)-1)*100:.1f} vs SPY {(c**(1/n)-1)*100:.1f}"
ex=sorted([(out[i][1]-(bench[i+1]/bench[i]-1),out[i][0]) for i in range(len(out))],reverse=True)[:3]
sk={y for _,y in ex};a=b=c=1
for i,(y,r,ra) in enumerate(out):
    if y in sk: continue
    a*=1+r;b*=1+ra;c*=bench[i+1]/bench[i]
print(f"{lab}: pre {pre*100:.2f}% AT {at*100:.2f}% LTshare {lt_share*100:.0f}% | 00-12 {half(2000,2012)} | 13-26 {half(2013,2026)} | no best3 {sorted(sk)} pre {(a**(1/23.75)-1)*100:.1f} AT {(b**(1/23.75)-1)*100:.1f} SPY {(c**(1/23.75)-1)*100:.1f}")
print(" ".join(f"{y%100:02d}:{r*100:+.0f}" for y,r,_ in out))
