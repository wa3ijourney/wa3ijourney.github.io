import hashlib, re, sys
s = open('index.html', encoding='utf-8').read()

A = '}else if(goCase){goCase(it.mission)};'
A2 = ('}else{try{var _u=String(it.use||"").split(":")[0];'
      'setToast(_u?("الحاجة دي بتتحط جوه مهمة «"+_u+"». افتح المهمة وحطها هناك.")'
      ':"الحاجة دي ملهاش مكان تحطها فيه هنا.");setTimeout(function(){setToast(null)},6000)}catch(_){}};')

m = re.search(r'if\(goCase\)setTimeout\(\(\)=>goCase\(it\.mission\),60\);setToast\(".*?"\);', s, re.S)
if not m:
    print('FAIL R2 anchor'); sys.exit(1)
B = m.group(0)
B2 = ('var _u2=String(it.use||"").split(":")[0];setToast(_u2?("خرجنا من المهمة الشغالة وحفظنا تقدمك. '
      'الحاجة دي بتتحط جوه مهمة «"+_u2+"»."):"خرجنا من المهمة الشغالة وحفظنا تقدمك.");')

m3 = re.search(r';setToast\(cu\?"فتحنا لك المهمة.*?let bBtn=', s, re.S)
if not m3:
    print('FAIL R3 anchor'); sys.exit(1)
C = m3.group(0)
C2 = (';if(cu){setToast("فتحنا لك المهمة. وصّلتك جنب المكان المعلّم. اضغط «"+cu.label+"».");'
      'setTimeout(()=>setToast(null),5500)}}catch(_){}};let bBtn=')

for old, new in ((A, A2), (B, B2), (C, C2)):
    if s.count(old) != 1:
        print('FAIL count', s.count(old), old[:50]); sys.exit(1)
    s = s.replace(old, new)

if '__wa3iAudio' in s or '<audio' in s or '/audio/' in s:
    print('FAIL audio markers'); sys.exit(1)
h = hashlib.md5(s.encode('utf-8')).hexdigest()
print('md5', h)
if h != 'a855d3cfeae64ac9ef415dd6323e2a36':
    print('FAIL md5 mismatch'); sys.exit(1)
open('beta-use2.html', 'w', encoding='utf-8').write(s)
print('wrote beta-use2.html')
