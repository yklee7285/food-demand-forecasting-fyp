"""The cooking-pot walkthrough: how the amount to prepare is built, one ingredient at a time."""
import json
from html import escape

import streamlit.components.v1 as components

import art

PERIODS = {"Teaching": "Teaching week", "Mid-Semester Break": "Mid-semester break", "Semester Break": "Semester break"}
MOODS = {"start": "hello", "add": "happy", "take": "okay", "forecast": "hello", "special": "okay", "margin": "streak",
         "total": "happy"}

PAGE = """<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,800&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}body{margin:0;font-family:Inter,'Segoe UI',sans-serif;color:#1e1033;background:transparent}
.wrap{display:grid;grid-template-columns:300px 1fr;gap:18px;align-items:start}
svg.pscene{width:300px;height:330px;display:block}
.talk{display:flex;gap:10px;align-items:flex-start;min-height:92px}
.talk .face{flex:none;width:64px}
.bubble{background:#fff;border:2px solid #1e1033;border-radius:14px;padding:10px 12px;font-size:15px;line-height:1.4;flex:1}
.total{font-family:'Bricolage Grotesque','Segoe UI',sans-serif;font-weight:800;font-size:42px;line-height:1;margin:10px 0 2px}
.total small{font-family:Inter,sans-serif;font-size:14px;font-weight:600;color:#4b4266;margin-left:6px}
ol{list-style:none;padding:0;margin:8px 0 12px;font-size:14px}
li{display:flex;justify-content:space-between;gap:10px;padding:4px 8px;border-radius:8px;opacity:.35;transition:opacity .3s,background .3s}
li.done{opacity:1}li.now{opacity:1;background:#ede9fe;font-weight:700}
li .up{color:#15803d}li .down{color:#b45309}
.btns{display:flex;gap:8px;flex-wrap:wrap}
button{font:600 14px Inter,sans-serif;border:1.5px solid #1e1033;border-radius:10px;background:#fff;padding:8px 14px;cursor:pointer;color:#1e1033}
button.main{background:#6d28d9;color:#fff;border-width:2px;box-shadow:3px 3px 0 #1e1033}
button:disabled{opacity:.4;cursor:default}
.fall{transition:transform .9s cubic-bezier(.5,0,.75,0),opacity .3s}
.fill{transition:transform .9s ease-out}
.steam path{stroke-dasharray:4 6}
.steam.on{animation:rise 2.4s ease-in-out infinite}
@keyframes rise{0%{transform:translateY(8px);opacity:0}40%{opacity:.9}100%{transform:translateY(-14px);opacity:0}}
.ladle{transition:transform .6s ease-in-out}
.ping{animation:ping .8s ease-out}
@keyframes ping{0%{transform:scale(1)}40%{transform:scale(1.12)}100%{transform:scale(1)}}
#stage{position:relative}
.scene{display:none;min-height:330px;padding:8px 4px}
.scene.on{display:block;animation:sin .5s ease-out both}
@keyframes sin{from{opacity:0;transform:translateX(30px)}to{opacity:1;transform:none}}
.hd{font-family:'Bricolage Grotesque','Segoe UI',sans-serif;font-weight:800;font-size:30px;margin:4px 0 14px}
.row{display:flex;gap:22px;align-items:center}
.stampx{display:inline-block;border:4px solid #15803d;color:#15803d;border-radius:12px;padding:6px 16px;font:800 24px 'Bricolage Grotesque',sans-serif;
 letter-spacing:.04em;transform:rotate(-6deg);animation:stampx .5s cubic-bezier(.2,1.6,.4,1) .5s both}
.stampx.out{border-color:#e5484d;color:#e5484d}
@keyframes stampx{0%{transform:rotate(-6deg) scale(2.4);opacity:0}100%{transform:rotate(-6deg) scale(1);opacity:1}}
.nums{display:flex;gap:26px;margin:18px 0 14px;font-size:15px;color:#4b4266}
.nums b{display:block;font:800 34px 'Bricolage Grotesque',sans-serif;color:#1e1033}
.gr{display:flex;gap:6px;align-items:center}
.gr i{width:13px;height:22px;border-radius:50%;background:#6d28d9;border:1.5px solid #1e1033;transform:rotate(25deg)}
.gr i.out{background:#e5484d}.gr i.drop{animation:drop .7s cubic-bezier(.3,1.4,.5,1) 1.3s both}
@keyframes drop{0%{transform:translateY(-60px) rotate(25deg);opacity:0}100%{transform:rotate(25deg);opacity:1}}
.title{background:#6d28d9 repeating-linear-gradient(115deg,transparent 0 22px,rgba(255,255,255,.09) 22px 27px);color:#fff;border:2px solid #1e1033;
 border-radius:16px;padding:40px 30px;margin-top:40px;animation:tin .6s cubic-bezier(.2,1.3,.4,1) both}
@keyframes tin{0%{transform:translateX(-60px) skewX(-8deg);opacity:0}100%{transform:none;opacity:1}}
.title .ep{font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#ddd6fe}
.title .t{font:800 40px 'Bricolage Grotesque',sans-serif;margin:6px 0}
.title .sub{font-size:18px;display:flex;align-items:center;gap:8px}
#skip{position:absolute;right:4px;top:4px;z-index:5}
@media (max-width:560px){.wrap{grid-template-columns:1fr}svg.pscene{margin:0 auto}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style>
<div id="stage">__PRELUDE__<button id="skip" style="display:none">Skip to the number</button>
<div class="wrap" id="pot">
<svg class="pscene" viewBox="0 0 300 330" role="img" aria-label="A cooking pot filling up to the amount to prepare">
 <defs><clipPath id="inside"><path d="M42 150 H258 V262 C258 296 230 312 150 312 C70 312 42 296 42 262Z"/></clipPath></defs>
 <g class="steam" id="steam" style="opacity:0" fill="none" stroke="#a59bc4" stroke-width="4" stroke-linecap="round">
  <path d="M110 118 C100 104 120 96 110 80"/><path d="M150 112 C140 98 160 90 150 74"/><path d="M190 118 C180 104 200 96 190 80"/></g>
 <path d="M42 150 H258 V262 C258 296 230 312 150 312 C70 312 42 296 42 262Z" fill="#faf8ff"/>
 <g clip-path="url(#inside)"><g id="fill" class="fill" style="transform-origin:150px 312px;transform-box:view-box;transform:scaleY(0)">
  <rect x="40" y="150" width="220" height="165" fill="#fbbf24"/><rect x="40" y="150" width="220" height="6" fill="#f59e0b"/></g></g>
 <line id="startline" x1="46" x2="254" stroke="#6d28d9" stroke-width="2" stroke-dasharray="6 5" opacity="0"/>
 <text id="startlab" x="252" font-size="11" text-anchor="end" fill="#4b4266" opacity="0">typical day</text>
 <path d="M42 150 H258 V262 C258 296 230 312 150 312 C70 312 42 296 42 262Z" fill="none" stroke="#1e1033" stroke-width="3"/>
 <rect x="30" y="140" width="240" height="14" rx="7" fill="#6d28d9" stroke="#1e1033" stroke-width="3"/>
 <path d="M30 176 H14 C8 176 8 196 14 196 H42 M270 176 H286 C292 176 292 196 286 196 H258" fill="none" stroke="#1e1033" stroke-width="3"/>
 <g id="drops"></g>
 <g id="ladle" class="ladle" style="transform:translate(0px,-200px)">
  <path d="M206 30 L176 170" stroke="#1e1033" stroke-width="5" stroke-linecap="round"/>
  <path d="M152 168 C152 188 196 188 196 168Z" fill="#a59bc4" stroke="#1e1033" stroke-width="3"/>
  <ellipse cx="174" cy="170" rx="18" ry="5" fill="#fbbf24"/></g>
</svg>
<div>
 <div class="talk"><div class="face" id="face"></div><div class="bubble" id="say" aria-live="polite"></div></div>
 <div class="total" id="total">0<small>meals</small></div>
 <ol id="list"></ol>
 <div class="btns"><button id="back">Back</button><button id="next" class="main">Next</button>
  <button id="play">Auto-play</button><button id="again">Start again</button></div>
</div></div></div>
<script>
var S=__STEPS__,F=__FACES__,i=-1,timer=null,shown=0;
var reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
var tots=S.map(function(s){return s.total}),lo=Math.min.apply(null,tots)*0.82,hi=Math.max.apply(null,tots)*1.04;
function frac(v){return Math.max(0.04,Math.min(1,(v-lo)/(hi-lo)))}
function ylevel(v){return 312-162*frac(v)}
function fmt(v){return Math.round(v).toLocaleString('en-US')}
var list=document.getElementById('list');
S.forEach(function(s,k){var li=document.createElement('li'),a=document.createElement('span'),b=document.createElement('span'),c=s.change;
 a.textContent=s.label;b.className=c>0?'up':c<0?'down':'';
 b.textContent=k===0||s.kind==='forecast'||s.kind==='total'?fmt(s.total):(c>0?'+':c<0?'−':'')+fmt(Math.abs(c));
 li.appendChild(a);li.appendChild(b);list.appendChild(li)});
var ING=['<ellipse rx="16" ry="11" fill="#fff" stroke="#1e1033" stroke-width="2.5"/><circle r="6" fill="#f59e0b"/>',
 '<path d="M-18 4 C-10 -12 12 -12 18 -2 C10 -6 -4 -4 -18 4Z" fill="#dc2626" stroke="#1e1033" stroke-width="2.5"/><path d="M18 -2 L24 -8" stroke="#15803d" stroke-width="3"/>',
 '<path d="M-14 6 C-14 -14 14 -14 14 6Z" fill="#fff" stroke="#1e1033" stroke-width="2.5"/><path d="M-6 -2 l2 1 M4 -4 l2 1" stroke="#ddd6fe" stroke-width="2"/>',
 '<ellipse rx="15" ry="8" fill="#16a34a" stroke="#1e1033" stroke-width="2.5" transform="rotate(-25)"/>',
 '<path d="M-12 -8 C0 -18 16 -6 8 6 C2 12 -10 8 -12 -8Z" fill="#b45309" stroke="#1e1033" stroke-width="2.5"/><path d="M8 6 L16 14" stroke="#1e1033" stroke-width="4" stroke-linecap="round"/>'];
var SAFE='<path d="M-24 8 C-24 -20 24 -20 24 8Z" fill="#fff" stroke="#1e1033" stroke-width="2.5"/><text y="2" font-size="10" text-anchor="middle" font-weight="700" fill="#6d28d9">safety</text>';
var STAR='<polygon points="0,-16 4,-4 16,0 4,4 0,16 -4,4 -16,0 -4,-4" fill="#ffb020" stroke="#1e1033" stroke-width="2"/>';
function drop(shape){var g=document.createElementNS('http://www.w3.org/2000/svg','g');var x=110+Math.random()*80;
 g.innerHTML=shape;g.setAttribute('transform','translate('+x+',-20)');document.getElementById('drops').appendChild(g);
 if(reduce){g.remove();return}
 var y0=-20,y1=ylevel(tots[i])+6,t0=null;
 function f(t){if(!t0)t0=t;var p=Math.min((t-t0)/800,1);var e=p*p;g.setAttribute('transform','translate('+x+','+(y0+(y1-y0)*e)+')');
  if(p<1)requestAnimationFrame(f);else{g.style.transition='opacity .3s';g.style.opacity=0;setTimeout(function(){g.remove()},300)}}
 requestAnimationFrame(f)}
function scoop(){var l=document.getElementById('ladle');if(reduce)return;l.style.transform='translate(0px,'+(ylevel(tots[i-1])-170)+'px)';
 setTimeout(function(){l.style.transform='translate(0px,-200px)'},700)}
function count(to){var from=shown,t0=null;shown=to;var el=document.getElementById('total');
 if(reduce){el.firstChild.nodeValue=fmt(to);return}
 function f(t){if(!t0)t0=t;var p=Math.min((t-t0)/900,1);el.firstChild.nodeValue=fmt(from+(to-from)*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)}
 requestAnimationFrame(f)}
function show(k){i=k;var s=S[i];
 document.getElementById('say').textContent=s.say;document.getElementById('face').innerHTML=F[s.kind];
 document.getElementById('fill').style.transform='scaleY('+frac(s.total)+')';
 var sl=document.getElementById('startline'),lab=document.getElementById('startlab'),y=ylevel(tots[0]);
 sl.setAttribute('y1',y);sl.setAttribute('y2',y);lab.setAttribute('y',y-5);sl.setAttribute('opacity',i>0?1:0);lab.setAttribute('opacity',i>0?1:0);
 if(s.kind==='add')drop(ING[i%ING.length]);if(s.kind==='take')scoop();if(s.kind==='margin')drop(SAFE);if(s.kind==='special')drop(STAR);
 var st=document.getElementById('steam');st.style.opacity=s.kind==='total'?1:0;st.classList.toggle('on',s.kind==='total');
 count(s.total);var tot=document.getElementById('total');tot.classList.remove('ping');void tot.offsetWidth;if(s.kind==='total'||s.kind==='forecast')tot.classList.add('ping');
 [].forEach.call(list.children,function(li,k){li.className=k<i?'done':k===i?'now':''});
 list.children[i].scrollIntoView({block:'nearest'});
 document.getElementById('back').disabled=i===0;document.getElementById('next').disabled=i===S.length-1}
function stop(){clearInterval(timer);timer=null;document.getElementById('play').textContent='Auto-play'}
document.getElementById('next').onclick=function(){stop();if(i<S.length-1)show(i+1)};
document.getElementById('back').onclick=function(){stop();if(i>0)show(i-1)};
document.getElementById('again').onclick=function(){stop();shown=0;show(0)};
document.getElementById('play').onclick=function(){if(timer){stop();return}if(i>=S.length-1){shown=0;show(0)}
 this.textContent='Pause';timer=setInterval(function(){if(i>=S.length-1){stop();return}show(i+1)},1900)};
show(0);
function countTo(el,to){if(reduce){el.textContent=fmt(to);return}var t0=null;
 function f(t){if(!t0)t0=t;var p=Math.min((t-t0)/1100,1);el.textContent=fmt(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)}requestAnimationFrame(f)}
var scenes=[].slice.call(document.querySelectorAll('.scene')),timers=[],potEl=document.getElementById('pot'),skip=document.getElementById('skip');
function toPot(last){timers.forEach(clearTimeout);scenes.forEach(function(s){s.classList.remove('on')});potEl.style.display='';skip.style.display='none';
 if(last){stop();shown=0;show(S.length-1)}else{shown=0;show(0);document.getElementById('play').click()}}
if(scenes.length){
 if(reduce){toPot(true)}else{
  potEl.style.display='none';skip.style.display='';skip.onclick=function(){toPot(true)};var t=0;
  scenes.forEach(function(s,k){timers.push(setTimeout(function(){scenes.forEach(function(o){o.classList.remove('on')});s.classList.add('on');
   [].forEach.call(s.querySelectorAll('[data-to]'),function(el){setTimeout(function(){countTo(el,+el.dataset.to)},600)})},t));
   t+=+s.dataset.ms});
  timers.push(setTimeout(function(){toPot(false)},t))}}
else if(__AUTO__&&!reduce){setTimeout(function(){document.getElementById('play').click()},500)}
</script>"""


def scenes(done=None, next_day=None, period=None):
    # Opening scenes for the end-of-day cutscene: the day just recorded (if any), then a title card for the next day.
    # done: dict with date, sold, leftover, ran_out, mood and grains (recent days as (date, ran_out), oldest first)
    out = ""
    if done:
        ran_out, when = done["ran_out"], f"{done['date']:%a %d %b}"
        stamp = '<span class="stampx out">Food ran out \u2715</span>' if ran_out else '<span class="stampx">Enough food!</span>'
        second = ('<div><b>0</b>food ran out before closing</div>' if ran_out else
                  f'<div><b data-to="{int(done["leftover"])}">0</b>meals left over</div>')
        grains = "".join(f'<i class="{"out " if r else ""}{"drop" if k == len(done["grains"]) - 1 else ""}"></i>'
                         for k, (_, r) in enumerate(done["grains"]))
        out += (f'<div class="scene" data-ms="3400"><div class="hd">{when}: day complete</div>'
                f'<div class="row"><div>{art.nasi(done["mood"], 110)}</div><div>{stamp}'
                f'<div class="nums"><div><b data-to="{int(done["sold"])}">0</b>meals sold</div>{second}</div>'
                f'<div class="gr">{grains}</div></div></div></div>')
    if next_day is not None:
        out += (f'<div class="scene" data-ms="1900"><div class="title"><div class="ep">Next up</div>'
                f'<div class="t">{next_day:%A %d %B}</div><div class="sub">{art.tray(period, 40)}'
                f'{escape(PERIODS.get(period, period or ""))}</div></div></div>')
    return out


def walkthrough(steps, prelude="", height=None, autoplay=True):
    # Draws the pot scene with the steps from insights.plan_steps; Nasi narrates each step. With opening scenes, they play
    # first and the pot then plays by itself; without them the pot plays by itself unless autoplay is off
    faces = {k: art.nasi(m, 60) for k, m in MOODS.items()}
    safe = lambda obj: json.dumps(obj).replace("</", "<\\/")
    page = (PAGE.replace("__AUTO__", "true" if autoplay else "false").replace("__PRELUDE__", prelude).replace("__STEPS__", safe(steps)).replace("__FACES__", safe(faces)))
    components.html(page, height=height or 250 + 29 * len(steps))
