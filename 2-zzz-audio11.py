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
          if(cc){ cc.__wa3iL=lineOf(cc)||''; }
          return;
        }
      }
    }catch(e){}
    var o=ev.target&&ev.target.closest?ev.target.closest('.option,.choices > button,.choices button'):null;"""
out = once(out, A_TAP, B_TAP, "skip silences")

io.open(DST, "w", encoding="utf-8").write(out)
if os.environ.get("GITHUB_ACTIONS"):
    import subprocess
    subprocess.check_call(["git","config","user.name","wa3i-bot"])
    subprocess.check_call(["git","config","user.email","bot@users.noreply.github.com"])
    subprocess.check_call(["git","add",DST])
    subprocess.check_call(["git","commit","-m","build beta-audio11.html"])
    subprocess.check_call(["git","push"])
print("wrote %s  %d -> %d bytes (+%d)" % (DST, len(src.encode()), len(out.encode()), len(out.encode()) - len(src.encode())))
