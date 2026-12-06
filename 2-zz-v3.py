import re, hashlib, sys, glob
NEW = {'seeds_palm':(1030,655),'flowers':(950,655),'cones':(1460,655),'survey':(1395,668),
 'soil':(1030,1000),'clean':(950,1000),'aid':(1460,1000),'juice':(1385,1000),
 'seeds_lemon':(920,815),'planner':(845,815),'folder':(1560,755),'sign':(1480,760),
 'papers':(940,880),'privacy':(1085,872),'factcard':(1405,885),'medbox':(1290,895),
 'flyers':(1660,715),'seeds_olive':(820,935),'safeposter':(740,935)}
assert len(NEW)==19
def patch(s,tag):
    for k,(x,y) in NEW.items():
        pat=re.compile(r'(\b'+k+r':\{x:)\d+(,y:)\d+')
        s,n=pat.subn(lambda m:m.group(1)+str(x)+m.group(2)+str(y),s)
        if n!=1: print('FAIL spot',k,n,tag); sys.exit(1)
    A='let owned=ids.filter(k=>items[k]),mT='
    A2='let owned=ids.filter(k=>items[k]&&!(g.used&&g.used[k])&&!(window.__wa3iPlaced&&window.__wa3iPlaced()[k])),mT='
    B='W("p",null,"لسه ما اشتريتش حاجة. ادخل المول واشتري، وبعدين تلاقي هنا كل حاجة ومهمة استخدامها.")'
    B2='W("p",null,ids.some(k=>items[k])?"كل اللي اشتريتيه اتحط مكانه ✓ اشتري حاجة جديدة من المول.":"لسه ما اشتريتش حاجة. ادخل المول واشتري، وبعدين تلاقي هنا كل حاجة ومهمة استخدامها.")'
    for a,b in ((A,A2),(B,B2)):
        if s.count(a)!=1: print('FAIL anchor',tag,s.count(a),a[:40]); sys.exit(1)
        s=s.replace(a,b)
    return s
for f in ('index.html','ios-install.html'):
    s=open(f,encoding='utf-8').read()
    if 'ids.some(k=>items[k])?' in s: print('already',f); continue
    s=patch(s,f)
    want={'index.html':'7177416e013ff3ecfe875b01b5625ee7','ios-install.html':'bed798f5b7f22ab121bd28e7711086f6'}[f]
    assert hashlib.md5(s.encode()).hexdigest()==want,'md5'
    open(f,'w',encoding='utf-8').write(s)
    print(f,hashlib.md5(s.encode()).hexdigest(),len(s.encode()))
