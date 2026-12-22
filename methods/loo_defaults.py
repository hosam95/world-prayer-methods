"""Which default predicts a country best when its own method is hidden (D-163)? Reads the 0.4.0 release in ../release."""
import sys,json,math,collections as K,statistics as S
sys.path.insert(0,'.')
import events as V, praycalc as P
C=json.load(open('../release/world-prayer-methods-0.4.0.json',encoding='utf-8'))['cities']
ci=V._data()[2]
cont={}
for l in open('../raw/countryInfo.txt',encoding='utf-8'):
    f=l.split('\t')
    if len(f)>8 and l[0]!='#': cont[f[0]]=f[8]
DAYS=['2027-%02d-15'%m for m in range(1,13)]
def d(a,b):
    r=math.radians;x=math.sin(r(a['lat']))*math.sin(r(b['lat']))+math.cos(r(a['lat']))*math.cos(r(b['lat']))*math.cos(r(a['lon']-b['lon']));return 6371*math.acos(max(-1,min(1,x)))
by=K.defaultdict(list)
for c in C:
    p=c['event_method']['parameters']
    if c['event_method']['basis']=='convention' or p.get('fajr_angle') is None or p.get('formula'):continue
    by[c['iso2']].append(c)
rep={i:max(v,key=lambda c:ci[c['city_id']]['pop_thousands']) for i,v in by.items()}
# majority method per country
def par(c):
    p=c['event_method']['parameters'];return p['fajr_angle'],p.get('isha_angle'),p.get('isha_interval_min'),(p.get('asr_school') or 'standard')
maj={i:K.Counter(par(c) for c in v).most_common(1)[0][0] for i,v in by.items()}
import functools
@functools.lru_cache(None)
def T(cid,p):
    c=ci[cid];o=[]
    for x in DAYS:
        t=P.compute(x,c['lat'],c['lon'],c['tz'],dict(fajr_angle=p[0],isha_angle=p[1],isha_interval_min=p[2],asr_school=p[3]));o.append((t['fajr'],t['isha'],t['asr']))
    return o
def err(cid,p,q):
    a,b=T(cid,p),T(cid,q);return [S.mean(abs(x[k]-y[k]) for x,y in zip(a,b) if x[k] is not None and y[k] is not None) for k in (0,1,2)]
G={'A':0,'B':1,'C':2,'D':3}
W={'A':4,'B':3,'C':2,'D':1}
def near(c,ex):
    o=[]
    for i,v in by.items():
        if i==ex:continue
        q=min(d(c,x) for x in v); o.append((q,i))
    return sorted(o)
def vote(ns,c,w=lambda q,i:1):
    f=K.Counter()
    for q,i in ns:f[maj[i]]+=w(q,i)
    return f
def nightang(i,c):
    p=maj[i]
    if p[1] is not None:return p[1]
    # interval -> equivalent angle at the target, by matching mean isha
    best=min((x/2 for x in range(24,41)),key=lambda a:abs(S.mean((x[1] or 0)-(y[1] or 0) for x,y in zip(T(c['city_id'],(18,a,None,'standard')),T(c['city_id'],(18,None,p[2],'standard'))))));return best
def wmed(xs):
    xs=sorted(xs);t=sum(w for _,w in xs);s=0
    for v,w in xs:
        s+=w
        if s>=t/2:return v
def med(c,ex,k,R,wg):
    ns=[n for n in near(c,ex)[:k] if n[0]<=R]
    if not ns:return (18,17,None,'standard')
    w=lambda q,i:(W[rep[i]['grade']] if wg else 1)
    f=wmed([(maj[i][0],w(q,i)) for q,i in ns]);s=wmed([(nightang(i,c),w(q,i)) for q,i in ns]);a=K.Counter()
    for q,i in ns:a[maj[i][3]]+=w(q,i)
    return (f,s,None,a.most_common(1)[0][0])
ST={'MWL 18/17':lambda c,i:(18,17,None,'standard'),'18/18':lambda c,i:(18,18,None,'standard'),'Egypt':lambda c,i:(19.5,17.5,None,'standard'),
'nearest':lambda c,i:maj[near(c,i)[0][1]]}
for k in(3,5):
    for R in(1500,3000,99999):
        for wg in(0,1):ST[f'med k{k} R{R} w{wg}']=lambda c,i,k=k,R=R,wg=wg:med(c,i,k,R,wg)
if __name__=='__main__':
    for lab,sel in [('all',lambda i:True)]+[(x,lambda i,x=x:cont[i]==x) for x in('AF','AS','EU','NA','SA','OC')]+[('grade A-C',lambda i:rep[i]['grade']<'D')]:
        ids=[i for i in rep if sel(i) and abs(rep[i]['lat'])<48]
        print('\n',lab,len(ids))
        for n,f in ST.items():
            e=[err(rep[i]['city_id'],f(rep[i],i),maj[i]) for i in ids]
            if e:print(f"  {n:18} fajr {S.mean(x[0] for x in e):5.1f} isha {S.mean(x[1] for x in e):5.1f} asr {S.mean(x[2] for x in e):5.1f} | >10min fajr {sum(x[0]>10 for x in e)} isha {sum(x[1]>10 for x in e)} asr {sum(x[2]>10 for x in e)}")
    print('\n by region')
    R={'SE Asia':'MY TH ID BN SG VN KH LA PH TL MM','E Asia':'CN JP TW HK KR KP MN MO','S Asia':'IN PK BD LK NP BT MV AF','C Asia':'KZ KG UZ TJ TM','Caucasus':'AZ GE AM TR IR',
    'Gulf':'SA AE QA KW BH OM YE','Levant':'JO LB SY PS IQ IL','N Africa':'EG LY TN DZ MA SD EH','W Africa':'ML SN CI NG MR GM GN GW SL LR BF GH TG BJ NE CV','C Africa':'CM CF GA CG GQ ST TD CD AO','E Africa':'KE TZ UG RW BI ET SO DJ ER SS MZ MW ZM MG KM YT SC MU RE','S Africa':'ZA ZW BW LS SZ NA MZ ZM MW',
    'Balkans':'BA AL XK ME MK BG HR SI RO RS GR','C Europe':'DE AT CH CZ SK HU PL LI SI','N Europe':'SE FI NO DK EE LV LT IS FO','W Europe':'FR BE NL LU ES PT IE GB IT MC AD','S America':'BR AR CL PE BO PY UY CO EC VE GF GY SR','Caribbean':'MQ VE GF TT BB','Oceania':'AU NZ FJ PG'}
    for n,s in R.items():
        ids=[i for i in s.split() if i in rep and abs(rep[i]['lat'])<56]
        a=[];b=[];sh=[]
        for i in ids:
            c=rep[i];o=[j for j in ids if j!=i]
            if not o:continue
            f=S.median([maj[j][0] for j in o]);q=S.median([nightang(j,c) for j in o]);h=K.Counter(maj[j][3] for j in o).most_common(1)[0][0]
            a.append(err(c['city_id'],(18,17,None,'standard'),maj[i]));b.append(err(c['city_id'],(f,q,None,h),maj[i]));
            m=lambda x:[round(z,1) for z in x]
        if a:
            c=rep[ids[0]];print(f"{n:10} n={len(a)} median {S.median([maj[j][0] for j in ids])}/{S.median([nightang(j,c) for j in ids])} asr {dict(K.Counter(maj[j][3][:3] for j in ids))}  18/17: {[round(S.mean(x[k] for x in a),1) for k in(0,1,2)]}  region: {[round(S.mean(x[k] for x in b),1) for k in(0,1,2)]}  ", {j:(maj[j][0],maj[j][1] or maj[j][2]) for j in ids})
