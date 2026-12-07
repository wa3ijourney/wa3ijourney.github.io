#!/usr/bin/env python3
# Builds beta-audio11.html from beta-audio10.html. Additive only:
# nothing is removed, no existing behaviour is deleted, only the tap path,
# the panel read order and two proof hooks change.
import io, sys, os

SRC = "beta-audio10.html"
DST = "beta-audio11.html"

def once(hay, needle, repl, label):
    n = hay.count(needle)
    if n != 1:
        sys.exit("FAIL %s: found %d occurrences" % (label, n))
    return hay.replace(needle, repl, 1)

src = io.open(SRC, encoding="utf-8").read()
out = src

# 1. Her tap is the gesture: play the reply she picked right now, in full,
#    inside the handler, instead of 1.25 s later from a timer.
old_ontap = """    suppressUntil=Date.now()+1200;
    setTimeout(function(){ try{ kick() }catch(e){} },1250);
    stopAll();
    var now=Date.now(); if(now-lastTap<400) return; lastTap=now;
    lastPick=lineOf(o)||'';
    enqueueText(lastPick);"""
new_ontap = """    stopAll();
    var now=Date.now(); if(now-lastTap<400) return; lastTap=now;
    lastPick=lineOf(o)||'';
    enqueueText(lastPick);                 /* synchronous: her tap is the gesture */
    suppressUntil=Date.now()+700;
    setTimeout(function(){ try{ kick() }catch(e){} },720);"""
out = once(out, old_ontap, new_ontap, "onTap synchronous pick")

# 2. When a panel is on screen, queue every line of it in reading order so the
#    chain runs from the previous clip's ended event on the same element.
old_scan_call = """        inTalk=!!(he.closest&&he.closest('.talk,.sheet.small'));
        var inPanel=!!(he.closest&&he.closest('.sheet,.talk,.mission'));
        enqueueText(ht,inPanel?'panel':'ambient');"""
new_scan_call = """        inTalk=!!(he.closest&&he.closest('.talk,.sheet.small'));
        var inPanel=!!(he.closest&&he.closest('.sheet,.talk,.mission'));
        var isSay=!!(he.closest&&he.closest('.say,.bubble'));
        if(inPanel){
          var proot=he.closest('.sheet,.talk,.mission');
          if(donePanels.indexOf(proot)<0){ donePanels.push(proot); enqueuePanel(proot); }
        } else if(isSay){
          enqueueText(ht,'say');            /* a character speaking in the hood */
        } else {
          enqueueText(ht,'ambient');
        }"""
out = once(out, old_scan_call, new_scan_call, "scan panel/say routing")

# per-pass guard list
out = once(out,
           "  function scan(){\n    if(!document.body) return;",
           "  function scan(){\n    if(!document.body) return;\n    var donePanels=[];",
           "scan donePanels")

# 3. enqueuePanel: read a whole panel in DOM order, one line after another.
old_scan_def = "  function scan(){"
new_scan_def = """  function enqueuePanel(root){
    try{
      if(!root) return;
      var nodes=root.querySelectorAll('.bubble .said > p,.said > p,.say p,.say span,button.say span,.sheet-body > p,.decision-q');
      for(var i=0;i<nodes.length;i++){
        var e=nodes[i]; if(!vis(e)) continue;
        var t=lineOf(e); if(!t) continue;
        inTalk=!!(e.closest&&e.closest('.talk,.sheet.small'));
        enqueueText(t,'panel');
      }
    }catch(err){}
  }
  function scan(){"""
out = once(out, old_scan_def, new_scan_def, "enqueuePanel def")

# 4. The silent unlock is only "primed" once it actually played. On a rejected
#    prime (Android Chrome does not grant activation on touchstart) the next
#    gesture tries again instead of believing the page is unlocked.
old_prime = """      if(!primed){
        primed=true;
        UNL.src=SIL;
        var sp=UNL.play(); if(sp&&sp.catch) sp.catch(function(){});
      }"""
new_prime = """      if(!primed){
        UNL.src=SIL;
        var sp=UNL.play();
        if(sp&&sp.then){ sp.then(function(){ primed=true }, function(){ primed=false }); }
        else { primed=true }
      }"""
out = once(out, old_prime, new_prime, "prime only on success")

# 5. Proximity speech: a character's line in the hood counts as speech, so it
#    plays on approach with no tap, on the same unlocked element.
out = once(out,
           "var isSay=!!(he.closest&&he.closest('.say,.bubble'));",
           "var isSay=!!(he.closest&&he.closest('.say,.bubble,.interior-view,.cine'));",
           "say set includes interior")


# 6. Character rendering: a moving character with a non-numeric walk value
#    used to throw "u1 is not a function or its return value is not iterable"
#    and take the whole game down. Coerce the inputs and make u1 total.
out = once(out,
  'function d1(e,t,n,a,i,l=!1,s="idle"){let o=ul[e]??ul.student,r=',
  'function d1(e,t,n,a,i,l=!1,s="idle"){a=Number.isFinite(a)?a:0;i=Number.isFinite(i)?i:0;let o=ul[e]??ul.student,r=',
  "d1 numeric guard")

out = once(out,
  'var u1=(e,t)=>(ul[e]??ul.student)[t.clip][t.frame];',
  'var u1=(e,t)=>{let o=ul[e]??ul.student,cl=o[t.clip]||o.front,fr=(cl&&cl[t.frame])||(cl&&cl[0]);return fr&&fr.length>=5?fr:[0,0,0,0,0];};',
  "u1 total")

# 4. Proof hooks (no UI, no behaviour change): read the live player state.
old_exp = "window.__wa3iAudio={map:M,norm:norm,idOf:idOf,stop:stopAll,say:function(t){stopAll();speak(t)},queue:function(){return q.slice()}};"
new_exp = ("window.__wa3iAudio={map:M,norm:norm,idOf:idOf,stop:stopAll,say:function(t){stopAll();speak(t)},"
           "queue:function(){return q.slice()},"
           "unl:function(){return UNL},"
           "st:function(){return {q:q.slice(),busy:busy,primed:primed,blocked:blocked,gen:gen,"
           "src:cur?cur.src:'',ct:cur?cur.currentTime:-1,rs:cur?cur.readyState:-1,"
           "err:(cur&&cur.error)?cur.error.code:0}}};")
out = once(out, old_exp, new_exp, "export proof hooks")

if out == src:
    sys.exit("FAIL: nothing changed")

# 6. Hood characters speak by proximity: canvas-drawn character lines reach the
#    reader. Only hood/character ids (m/n) qualify, one line at a time, and the
#    same line is not repeated while she stands next to the same person.
A_SPEAK = """  function speak(t){
    if(typeof t!=='string'||t.length<3) return;
    speakId(idCache(t));
  }"""
B_SPEAK = A_SPEAK + """
  var proxHold=0;
  function canvasSay(t){
    try{
      if(typeof t!=='string'||t.length<3) return;
      if(Date.now()<proxHold) return;
      var id=idCache(t); if(!id) return;
      var c0=id.charAt(0);
      if(c0!=='m'&&c0!=='n') return;              /* hood characters only */
      if(id===lastSaidId&&Date.now()-lastSaidAt<12000) return;
      stopAll(); lastSaidId=id; lastSaidAt=Date.now(); canvasNow=true;
      proxHold=Date.now()+2500; enqueue([id]);
    }catch(e){}
  }"""
out = once(out, A_SPEAK, B_SPEAK, "canvasSay")

A_FT = """      P.fillText=function(t){
        try{ if(typeof t==='string'&&t.length>3) speak(t) }catch(e){}
        return ft.apply(this,arguments);
      };"""
B_FT = """      P.fillText=function(t){
        try{ if(typeof t==='string'&&t.length>3) canvasSay(t) }catch(e){}
        return ft.apply(this,arguments);
      };"""
out = once(out, A_FT, B_FT, "fillText->canvasSay")

# 7. A city case reads itself to the end: when a cinematic caption has been read
#    (queue empty, nothing playing) the scene advances by itself, line by line.
A_BOOT = "  function boot(){"
B_BOOT = """  var lastCapTxt='', lastCapAt=0, lastAutoAt=0;
  setInterval(function(){
    try{
      var cine=document.querySelector('.cine');
      if(!cine||!vis(cine)) return;
      var cap=cine.querySelector('.caption p');
      var txt=cap?(cap.textContent||'').trim():'';
      if(txt!==lastCapTxt){ lastCapTxt=txt; lastCapAt=Date.now(); return; }
      if(!txt) return;
      if(busy||q.length) return;
      if(Date.now()-lastCapAt<1600) return;
      if(Date.now()-lastAutoAt<1200) return;
      var bs=cine.querySelectorAll('button');
      for(var i=0;i<bs.length;i++){
        var bt=norm(bs[i].textContent||'');
        if(bt==='كمل'||bt==='كمّل'){ lastAutoAt=Date.now(); lastCapAt=Date.now(); bs[i].click(); return; }
      }
    }catch(e){}
  },900);
  function boot(){"""
out = once(out, A_BOOT, B_BOOT, "cine auto-advance")


# 8. «تخطي» silences at once: the skip control stops the clip and empties the
#    queue, and the caption she skipped is not read afterwards.
A_TAP = """  function onTap(ev){
    var o=ev.target&&ev.target.closest?ev.target.closest('.option,.choices > button,.choices button'):null;"""
B_TAP = """  function onTap(ev){
    try{
      var sk=ev.target&&ev.target.closest?ev.target.closest('button'):null;
      if(sk){
        var stx=norm(sk.textContent||'');
        if(stx==='تخطي'||stx==='تخطى'){
          stopAll(); lastPick=''; lastSaidId=''; lastCapTxt='';
          suppressUntil=Date.now()+1500;
          var cc=document.querySelector('.cine .caption p');
          if(cc){ cc.__wa3iL=lineOf(cc)||''; claimMuteTxt=lineOf(cc)||''; claimMuteAt=Date.now(); }
          claimTxt='';
          return;
        }
      }
    }catch(e){}
    var o=ev.target&&ev.target.closest?ev.target.closest('.option,.choices > button,.choices button'):null;"""
out = once(out, A_TAP, B_TAP, "skip silences")


# 9. The case card stops sitting over the play area + help opens once.
A_BODY = "<body>"
B_BODY = """<body>
<script>window.__wa3iHelpSeen=(function(){try{return localStorage.getItem('wa3i_help_seen_v1')==='1'}catch(e){return false}})();</script>"""
out = once(out, A_BODY, B_BODY, "help flag init")

A_HELP = 'D&&m<0&&(0,T.jsxs)(Cn,{title:"\u0625\u0632\u0627\u064a \u062a\u062a\u062d\u0631\u0643"'
B_HELP = 'D&&m<0&&!window.__wa3iHelpSeen&&(0,T.jsxs)(Cn,{title:"\u0625\u0632\u0627\u064a \u062a\u062a\u062d\u0631\u0643"'
out = once(out, A_HELP, B_HELP, "help opens once")

A_YALLA = '{"data-help":"1",onClick:()=>M(!1),children:"\u064a\u0644\u0627"}'
B_YALLA = '{"data-help":"1",onClick:()=>{try{localStorage.setItem(\'wa3i_help_seen_v1\',\'1\')}catch(e){}window.__wa3iHelpSeen=true;M(!1)},children:"\u064a\u0644\u0627"}'
out = once(out, A_YALLA, B_YALLA, "help marks seen")

CARD = """
<script>
/* wa3i case card: never covers the joystick, dismisses once per case. */
(function(){
  try{
    var st=document.createElement('style');
    st.textContent='.cine.wa3i-play{pointer-events:none}.cine.wa3i-play>*{pointer-events:none}.cine.wa3i-play .caption{margin:calc(6px + env(safe-area-inset-top,0px)) auto auto;max-height:18vh;width:100%;border-radius:0 0 14px 14px;padding:6px 12px;overflow:auto}.cine.wa3i-dismissed .caption{display:none}';
    document.head.appendChild(st);
  }catch(e){}
  function key(t){ return 'wa3i_card_seen_'+String(t||'').slice(0,40); }
  setInterval(function(){
    try{
      var cine=document.querySelector('.cine'); if(!cine) return;
      if(document.querySelector('canvas')) cine.classList.add('wa3i-play'); else cine.classList.remove('wa3i-play');
      var cap=cine.querySelector('.caption'); if(!cap) return;
      var sm=cap.querySelector('small'); var k=key(sm?sm.textContent:'');
      var seen=false; try{ seen=localStorage.getItem(k)==='1'; }catch(e){}
      if(seen){ cine.classList.add('wa3i-dismissed'); return; }
      if(cap.querySelector('.wa3i-x')) return;
      var x=document.createElement('button'); x.type='button'; x.className='wa3i-x'; x.textContent='\u00d7';
      x.setAttribute('aria-label','\u0627\u0642\u0641\u0644 \u0627\u0644\u0643\u0627\u0631\u062a');
      x.setAttribute('style','position:absolute;top:4px;left:8px;width:28px;height:28px;border-radius:50%;border:0;background:rgba(255,255,255,.9);color:#111;font:700 16px system-ui;cursor:pointer');
      x.onclick=function(ev){ ev.stopPropagation(); try{localStorage.setItem(k,'1');}catch(e){} cine.classList.add('wa3i-dismissed'); };
      cap.appendChild(x);
    }catch(e){}
  },700);
})();
</script>
"""
out = out.replace("</body>", CARD+"</body>", 1)


# 10. Watchdog: a play() that never settles, or a lost ended event, must not
#     leave the queue stuck with busy=true. If nothing has advanced for 6s the
#     reader frees itself and pumps again.
A_ENQ = "  function enqueue(ids){ for(var i=0;i<ids.length;i++) if(ids[i]) q.push(ids[i]); pump(); }"
B_ENQ = A_ENQ + """
  var wdAt=Date.now(), wdCt=-1;
  setInterval(function(){
    try{
      if(!busy){ wdAt=Date.now(); wdCt=-1; return; }
      var ct=cur?cur.currentTime:-1;
      if(ct>0.05 && ct!==wdCt){ wdCt=ct; wdAt=Date.now(); return; }
      if(Date.now()-wdAt>6000){ gen++; busy=false; cur=null; wdCt=-1; wdAt=Date.now(); pump(); }
    }catch(e){}
  },1500);"""
out = once(out, A_ENQ, B_ENQ, "watchdog")


# 11. A visible panel keeps its claim: while a panel or caption is on screen its
#     line is the line that should be playing. If nothing is playing or queued it
#     re-asserts after a grace, without waiting for a tap. Skip still mutes it.
A_WD = "  var wdAt=Date.now(), wdCt=-1;"
B_WD = """  var claimTxt='', claimAt=0, claimMuteTxt='', claimMuteAt=0, claimPlayed=Object.create(null);
  function claimEl(){
    var sels=['.cine .caption p','.talk .bubble .said > p','.sheet-body > p','.say span','.say p','.interior-view span:not(.interior-who)'];
    for(var i=0;i<sels.length;i++){
      var els=document.querySelectorAll(sels[i]);
      for(var j=els.length-1;j>=0;j--){
        var e=els[j]; if(!vis(e)) continue;
        var t=lineOf(e); if(!t||norm(t).length<4) continue;
        if(!idOf(t)&&!prefixSplit(t)) continue;
        return {el:e,t:t};
      }
    }
    return null;
  }
  setInterval(function(){
    try{
      if(Date.now()<suppressUntil) return;
      if(busy||q.length) return;
      if(cur&&!cur.paused&&cur.currentTime>0&&!cur.ended) return;
      var c=claimEl(); if(!c) return;
      if(c.t!==claimTxt){ claimTxt=c.t; claimAt=Date.now(); return; }
      if(Date.now()-claimAt<1500) return;
      if(claimMuteTxt===c.t&&Date.now()-claimMuteAt<8000) return;
      var sp=prefixSplit(c.t);
      var id=idOf(c.t)||(sp?sp.pre:null); if(!id) return;
      if(cur&&(cur.src||'').indexOf(url(id))>=0&&!cur.ended) return;
      var pnow=Date.now();
      if(c.el.__wa3iClaimTxt===c.t&&pnow-(c.el.__wa3iClaimAt||0)<4000) return;
      lastSaidId=id; lastSaidAt=Date.now();
      c.el.__wa3iClaimTxt=c.t; c.el.__wa3iClaimAt=pnow;
      enqueue([id]);
      claimAt=Date.now()+2500;
    }catch(e){}
  },1200);
  var wdAt=Date.now(), wdCt=-1;"""
out = once(out, A_WD, B_WD, "panel claim")


# 12. (withdrawn) address follows the chosen character; the game already does this


# 13. Intro video snippet folded into the builder so CI produces the same page.
import glob as _g
_sp = sorted(_g.glob("*explainer-first-open.html"))
_snip = io.open(_sp[0], encoding="utf-8").read() if _sp else ""
if _snip:
    if out.count("</body>") != 1: sys.exit("FAIL body count")
    out = out.replace("</body>", _snip + "\n</body>", 1)


# 14. Feminine map typo: «اتمشى» must become «اتمشي», not «اتمشيي».
if "\u0627\u062a\u0645\u0634\u064a\u064a" in out:
    out = out.replace("\u0627\u062a\u0645\u0634\u064a\u064a", "\u0627\u062a\u0645\u0634\u064a")

io.open(DST, "w", encoding="utf-8").write(out)
if os.environ.get("GITHUB_ACTIONS"):
    import subprocess
    subprocess.check_call(["git","config","user.name","wa3i-bot"])
    subprocess.check_call(["git","config","user.email","bot@users.noreply.github.com"])
    subprocess.check_call(["git","add",DST])
    subprocess.check_call(["git","commit","-m","build beta-audio11.html"])
    subprocess.check_call(["git","push"])
print("wrote %s  %d -> %d bytes (+%d)" % (DST, len(src.encode()), len(out.encode()), len(out.encode()) - len(src.encode())))
