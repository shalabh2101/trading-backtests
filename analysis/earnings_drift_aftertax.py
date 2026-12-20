import sys, math
# rows: year,start,end,realized
def aftertax(rows, rate=0.35):
    eq=1.0; carry=0.0; out=[]
    for y,s,e,r in rows:
        ret=e/s-1
        g=r-carry
        if g>0: tax=rate*g; carry=0
        else: tax=0; carry=-g
        f=tax/s
        eq*=1+ret-f
        out.append((y,ret,ret-f))
    yrs=len(rows)-0.25  # 2000-01..2026-09
    return eq**(1/yrs)-1, out
A=[(2000,74000,59687,-7004),(2001,59687,83189,3972),(2002,83189,78724,-1512),(2003,78724,128520,46948),(2004,128520,136664,6353),(2005,136664,150695,13823),(2006,150695,155989,15663),(2007,155989,175268,27598),(2008,175268,140233,-37933),(2009,140233,215032,50936),(2010,215032,259569,35082),(2011,259569,234964,-9705),(2012,234964,276816,45636),(2013,276816,390627,97200),(2014,390627,413494,25182),(2015,413494,429644,53770),(2016,429644,510755,20871),(2017,510755,605617,116285),(2018,605617,650263,113502),(2019,650263,795585,62475),(2020,795585,1081855,157785),(2021,1081855,1374581,474630),(2022,1374581,984049,-426281),(2023,984049,1225501,39341),(2024,1225501,1275234,234090),(2025,1275234,1451571,167928),(2026,1451571,1848698,405402)]
B={2000:(91.50687,84.07128),2001:84.1,2002:73.4}
bench=[91.50687,84.1,73.4,58.1,71.9,81.4,85.7,97.9,105.0,65.1,83.6,95.0,97.6,112.7,148.1,171.2,172.4,193.1,233.2,220.4,292.6,340.4,435.9,363.6,459.7,587.8,680.4,759.92]
c,o=aftertax(A)
pre=(1848698/74000)**(1/26.75)-1
print(f"A pre {pre*100:.2f}% after-tax {c*100:.2f}%")
spy=(759.92/91.50687)**(1/26.75)-1
# SPY after tax: dividend drag ~1.9%*0.214 ~0.4pt; liquidation at end 21.4% of gain
hold=spy-0.004
liq=((1+hold)**26.75*(1-0.214)+0.214)**(1/26.75)-1
print(f"SPY pre {spy*100:.2f}% after-tax hold {hold*100:.2f}% liquidate {liq*100:.2f}%")
print("year A  SPY  A-after")
for i,(y,r,ra) in enumerate(o):
    sr=bench[i+1]/bench[i]-1
    print(y, f"{r*100:6.1f} {sr*100:6.1f} {ra*100:6.1f}")
def halves(lo,hi):
    a=1;s=1;at=1
    for i,(y,r,ra) in enumerate(o):
        if lo<=y<=hi: a*=1+r; at*=1+ra; s*=bench[i+1]/bench[i]
    n=hi-lo+1 if hi<2026 else hi-lo+0.75
    return a**(1/n)-1, at**(1/n)-1, s**(1/n)-1
for lo,hi in [(2000,2012),(2013,2026)]:
    print(lo,hi, ["%.2f%%"%(x*100) for x in halves(lo,hi)])
# without best 3 years of excess
ex=sorted([(o[i][1]-(bench[i+1]/bench[i]-1),o[i][0]) for i in range(len(o))],reverse=True)
print("best excess years",ex[:3])
print("---- R control")
Rend=[79.6,94.2,79.2,100.5,112.4,114.2,124.3,126.8,94.5,112.4,139.3,127.2,142.5,177.8,193.6,194.5,248.2,274.3,230.1,276.2,303.7,410.6,377.9,400.7,438.4,478.0,464.755]
Rreal=[1.1,13.1,-13.2,18.6,10.5,2.4,16.4,13.8,-45.0,18.4,16.0,-7.0,16.6,32.8,7.0,23.7,13.5,55.5,-12.6,2.3,7.3,139.4,-49.9,-16.2,114.6,28.9,-3.6]
st=[74.0]+Rend[:-1]
R=[(2000+i,st[i],Rend[i],Rreal[i]) for i in range(27)]
cR,oR=aftertax(R)
print(f"R pre {((464.755/74)**(1/26.75)-1)*100:.2f}% AT {cR*100:.2f}%")
o_save=o
o=oR
for lo,hi in [(2000,2012),(2013,2026)]:
    print("R",lo,hi, ["%.2f%%"%(x*100) for x in halves(lo,hi)])
o=o_save
print("A-R by year:", " ".join(f"{y%100:02d}:{(a[1]-b[1])*100:+.0f}" for a,b,y in zip(o,oR,range(2000,2027))))
d=[a[1]-b[1] for a,b in zip(o,oR)]
import statistics as s2
print("mean A-R per yr", s2.mean(d)*100, "ci", 1.96*s2.stdev(d)/math.sqrt(27)*100, "first13", s2.mean(d[:13])*100, "last14", s2.mean(d[13:])*100)
print("---- without best 3 excess years")
skip={2001,2003,2009}
a=s=at=1
for i,(y,r,ra) in enumerate(o):
    if y in skip: continue
    a*=1+r; at*=1+ra; s*=bench[i+1]/bench[i]
n=26.75-3
print("A pre %.2f AT %.2f SPY pre %.2f"%((a**(1/n)-1)*100,(at**(1/n)-1)*100,(s**(1/n)-1)*100))
print("---- BD")
E=[67.0,61.4,49.6,61.2,67.5,71.4,80.5,84.3,59.7,74.5,80.8,81.7,94.7,125.8,142.1,143.9,163.2,209.1,195.0,248.8,355.2,475.9,400.3,501.1,651.4,698.3,912.9]
Rl=[0,0,0,0,-5.7,1.4,2.0,9.3,-7.0,-1.1,-2.8,2.3,11.5,23.2,18.7,16.0,8.9,41.7,15.4,12.1,85.2,157.3,-38.3,6.8,179.7,101.1,213.7]
st=[74.0]+E[:-1]
BD=[(2000+i,st[i],E[i],Rl[i]) for i in range(27)]
for rate in (0.35,0.214):
    c,oo=aftertax(BD,rate); print(f"BD pre {((912.9/74)**(1/26.75)-1)*100:.2f}% AT@{rate} {c*100:.2f}%")
c,o=aftertax(BD)
for lo,hi in [(2000,2012),(2013,2026)]:
    print("BD",lo,hi, ["%.2f%%"%(x*100) for x in halves(lo,hi)])
ex=sorted([(o[i][1]-(bench[i+1]/bench[i]-1),o[i][0]) for i in range(len(o))],reverse=True)
print("best", ex[:3])
skip={y for _,y in ex[:3]}
a=s=at=1
for i,(y,r,ra) in enumerate(o):
    if y in skip: continue
    a*=1+r; at*=1+ra; s*=bench[i+1]/bench[i]
n=23.75; print("no best3 BD pre %.2f AT %.2f SPY %.2f"%((a**(1/n)-1)*100,(at**(1/n)-1)*100,(s**(1/n)-1)*100))
print(" ".join(f"{y%100:02d}:{r*100:+.0f}/{(bench[i+1]/bench[i]-1)*100:+.0f}" for i,(y,r,ra) in enumerate(o)))
