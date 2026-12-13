(function(){
var RM=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function vt(fn){if(document.startViewTransition&&!RM)document.startViewTransition(fn);else fn();}
/* clocks */
var C=[['Tokyo','Asia/Tokyo',540,930],['London','Europe/London',480,990],['New York','America/New_York',570,960]];
var ck=document.getElementById('ck');
var clocks=C.map(function(c){var d=document.createElement('div');d.className='cl';d.innerHTML='<span class="tm"></span><span class="cn">'+c[0]+'</span><span class="cs"><i></i><b></b></span>';ck.appendChild(d);
return{c:c,d:d,t:d.querySelector('.tm'),s:d.querySelector('.cs b'),f:new Intl.DateTimeFormat('en-GB',{timeZone:c[1],hour:'2-digit',minute:'2-digit',second:'2-digit',weekday:'short',hour12:false})};});
var age=document.getElementById('age'),iso=new Date(age.dataset.iso);
function tick(){var now=new Date();clocks.forEach(function(k){var o={};k.f.formatToParts(now).forEach(function(p){o[p.type]=p.value});var H=+o.hour%24,M=+o.minute,m=H*60+M;
var op=o.weekday!=='Sat'&&o.weekday!=='Sun'&&m>=k.c[2]&&m<k.c[3];k.d.classList.toggle('open',op);k.t.innerHTML=(H%12||12)+':'+o.minute+'<small>'+(H<12?'AM':'PM')+'</small>';k.s.textContent=op?'Open':'Closed';});
var mins=Math.max(0,Math.round((now-iso)/60000)),txt=mins<1?'just now':mins<60?mins+' min ago':mins<1440?Math.floor(mins/60)+'h '+(mins%60)+'m ago':Math.floor(mins/1440)+'d ago';
age.textContent=txt;age.classList.toggle('old',mins>180);}
tick();setInterval(tick,1000);
/* news */
var ns=document.getElementById('ns'),cards=ns.querySelectorAll('.nc'),nn=document.getElementById('nn'),bar=document.getElementById('npb'),ni=0,DUR=RM?9000:6500,left=DUR,lastT=performance.now(),paused=false;
var nw=ns.closest('.nw');nw.addEventListener('mouseenter',function(){paused=true});nw.addEventListener('mouseleave',function(){paused=false});nw.addEventListener('focusin',function(){paused=true});nw.addEventListener('focusout',function(){paused=false});
function runBar(){bar.classList.remove('run');void bar.offsetWidth;bar.style.setProperty('--dur',DUR+'ms');bar.classList.add('run');}
function show(i){cards[ni].classList.remove('on');ni=(i+cards.length)%cards.length;cards[ni].classList.add('on');nn.textContent=(ni+1)+' / '+cards.length;left=DUR;runBar();}
runBar();
(function loop(t){var dt=t-lastT;lastT=t;if(!paused&&!document.hidden){left-=dt;if(left<=0)show(ni+1);}requestAnimationFrame(loop);})(performance.now());
/* filters, sort, view */
var tiles=document.getElementById('tiles'),list=document.getElementById('list'),rows=document.getElementById('rows'),em=document.getElementById('em');
var st={f:'all',s:'g',v:'cards'};
function key(el){var m=+el.dataset.m,c=+el.dataset.c;return st.s==='g'?+el.dataset.g:st.s==='x'?-(Math.abs(m+c)*100+Math.abs(m)):st.s==='m'?-(Math.abs(m)*100+Math.abs(c)):-(Math.abs(c)*100+Math.abs(m));}
function apply(){[tiles,rows].forEach(function(box){var els=[].slice.call(box.children);els.sort(function(a,b){return key(a)-key(b)});els.forEach(function(el){el.hidden=!(st.f==='all'||el.dataset.f===st.f);box.appendChild(el);});});
tiles.hidden=st.v!=='cards';list.hidden=st.v!=='table';em.hidden=!!tiles.querySelector('.tile:not([hidden])');}
function setOn(sel,el){document.querySelectorAll(sel).forEach(function(b){b.classList.toggle('on',b===el)});}
function toAssets(){var fb=document.getElementById('fb'),y=document.getElementById('assets').getBoundingClientRect().top+scrollY;if(scrollY<y-40||scrollY>y+400)scrollTo({top:y,behavior:RM?'auto':'smooth'});}
document.querySelectorAll('.f').forEach(function(b){b.addEventListener('click',function(){st.f=b.dataset.f;vt(function(){setOn('.f',b);apply();});toAssets();});});
document.querySelectorAll('[data-s]').forEach(function(b){b.addEventListener('click',function(){st.s=b.dataset.s;vt(function(){setOn('[data-s]',b);apply();});});});
document.querySelectorAll('[data-v]').forEach(function(b){b.addEventListener('click',function(){st.v=b.dataset.v;vt(function(){setOn('[data-v]',b);apply();});});});
/* spotlight */
tiles.addEventListener('pointermove',function(ev){var t=ev.target.closest('.tile');if(!t)return;var r=t.getBoundingClientRect();t.style.setProperty('--mx',(ev.clientX-r.left)+'px');t.style.setProperty('--my',(ev.clientY-r.top)+'px');});
/* count-up and scale reveal */
function count(el){var n=+el.dataset.n,s=performance.now(),d=900;function f(t){var p=Math.min(1,(t-s)/d),e=1-Math.pow(1-p,3),v=Math.round(n*e);el.textContent=v>0?'+'+v:v<0?'−'+(-v):'0';if(p<1)requestAnimationFrame(f);}requestAnimationFrame(f);}
if(!RM&&'IntersectionObserver'in window){var io=new IntersectionObserver(function(es){es.forEach(function(x){if(!x.isIntersecting)return;var t=x.target;io.unobserve(t);requestAnimationFrame(function(){t.classList.remove('pre')});t.querySelectorAll('.v[data-n]').forEach(count);});},{threshold:.25});
document.querySelectorAll('.tile').forEach(function(t,i){t.classList.add('pre');io.observe(t);});}
/* drawer */
var ov=document.getElementById('ov'),sh=document.getElementById('sheet'),cur=null,last=null,toast=document.getElementById('toast');
function order(){var box=st.v==='cards'?tiles:rows;return[].slice.call(box.children).filter(function(e){return!e.hidden}).map(function(e){return e.dataset.k});}
function open(k,from){var tp=document.getElementById('d-'+k);if(!tp)return;cur=k;if(from)last=from;sh.className='sheet '+tp.dataset.c;sh.innerHTML='';sh.appendChild(tp.content.cloneNode(true));sh.scrollTop=0;
ov.classList.add('on');document.body.style.overflow='hidden';
sh.querySelector('.x').onclick=close;sh.querySelector('.pv').onclick=function(){step(-1)};sh.querySelector('.nx').onclick=function(){step(1)};
sh.querySelector('.share').onclick=function(){shareOpen(tp,sh)};charts(sh,k);sh.querySelector('.x').focus({preventScroll:true});}
function step(d){var o=order(),i=o.indexOf(cur);if(i<0)o=[].slice.call(tiles.children).map(function(e){return e.dataset.k}),i=o.indexOf(cur);open(o[(i+d+o.length)%o.length]);}
function close(){ov.classList.remove('on');document.body.style.overflow='';cur=null;if(last)last.focus({preventScroll:true});}
function say(t){toast.textContent=t;toast.classList.add('on');clearTimeout(say.t);say.t=setTimeout(function(){toast.classList.remove('on')},2200);}
var SITE='https://aethernode.github.io/mac-and-cheese/',ASOF=(document.querySelector('.asof')||{}).firstChild;ASOF=ASOF?ASOF.textContent.trim():'';
function col(v){return v<0?'#FF6A3D':v>0?'#4EE3AE':'#F4F1E6'}
function sn(v){return v>0?'+'+v:v<0?'−'+(-v):'0'}
function rr(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function card(d){var W=1080,H=1350,cv=document.createElement('canvas');cv.width=W;cv.height=H;var c=cv.getContext('2d'),F='Fraunces, Georgia, serif',m=+d.mac,k=+d.cheese,acc=d.c.indexOf('y')>0?'#FFD23F':col(m||k);
function ls(v){if('letterSpacing'in c)c.letterSpacing=v+'px'}
c.fillStyle='#000';c.fillRect(0,0,W,H);var g=c.createRadialGradient(0,0,0,0,0,900);g.addColorStop(0,acc+'40');g.addColorStop(1,acc+'00');c.fillStyle=g;c.fillRect(0,0,W,H);
c.save();c.translate(80,80);rr(c,0,0,104,104,26);c.fillStyle='#000';c.fill();c.lineWidth=4;c.strokeStyle='#FFD23F';c.stroke();c.translate(12,24);c.scale(1.33,1.33);c.beginPath();c.moveTo(4,42);c.lineTo(18,31);c.lineTo(27,35);c.lineTo(40,20);c.lineTo(48,25);c.lineTo(60,8);c.lineTo(60,42);c.closePath();c.fillStyle='#FFD23F';c.fill();c.fillStyle='#000';[[46,34,4],[30,39,2.6],[53,22,2.4]].forEach(function(p){c.beginPath();c.arc(p[0],p[1],p[2],0,7);c.fill()});c.restore();
ls(0);c.textBaseline='alphabetic';c.font='600 64px '+F;c.fillStyle='#F4F1E6';var x=212;c.fillText('Mac ',x,155);x+=c.measureText('Mac ').width;c.font='italic 500 64px '+F;c.fillStyle='#FFD23F';c.fillText('&',x,155);x+=c.measureText('&').width;c.font='600 64px '+F;c.fillStyle='#F4F1E6';c.fillText(' Cheese',x,155);
ls(1);c.font='600 30px '+F;c.fillStyle='#FFD23F';c.fillText(d.group,80,330);
ls(-2);c.font='600 120px '+F;c.fillStyle='#F4F1E6';c.fillText(d.name,74,450);
ls(1);c.font='500 32px '+F;c.fillStyle='rgba(244,241,230,.6)';c.fillText(d.px+'  ·  '+d.d5+'% in 5 days',80,505);
[[80,'Mac',m],[580,'Cheese',k]].forEach(function(p){var X=p[0];ls(1);c.font='600 34px '+F;c.fillStyle='#F4F1E6';c.fillText(p[1],X,640);ls(-6);c.font='500 250px '+F;c.fillStyle=col(p[2]);c.fillText(sn(p[2]).replace('\u2212','\u2013'),X-10,870);ls(0);
var w=420,y=920;c.fillStyle='rgba(244,241,230,.25)';rr(c,X,y-2,w,4,2);c.fill();c.fillRect(X+w/2-1,y-12,2,24);c.fillStyle=col(p[2]);rr(c,X+(p[2]+10)/20*w-5,y-16,10,32,5);c.fill();c.font='600 24px '+F;c.fillStyle='rgba(244,241,230,.55)';c.fillText('−10',X,y+50);c.textAlign='center';c.fillText('0',X+w/2,y+50);c.textAlign='right';c.fillText('+10',X+w,y+50);c.textAlign='left';});
ls(0);c.font='600 36px '+F;c.fillStyle=acc;c.fillText(d.state,80,1080);
ls(0);c.font='500 46px '+F;c.fillStyle='#F4F1E6';c.fillText(d.name+' is a '+sn(m)+' on Mac & Cheese.',80,1160);
c.fillStyle='rgba(244,241,230,.18)';c.fillRect(80,1205,920,2);ls(0);c.font='600 26px '+F;c.fillStyle='rgba(244,241,230,.6)';c.fillText(ASOF,80,1255);ls(1);c.font='600 28px '+F;c.fillStyle='#FFD23F';c.fillText(SITE.replace('https://','').replace(/\/$/,''),80,1300);
return new Promise(function(r){cv.toBlob(r,'image/png')});}
function dl(blob,name){var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},1500)}
function shareOpen(tp,sh){var box=sh.querySelector('.shm');if(!box.hidden){box.hidden=true;return}box.hidden=false;var d={name:tp.dataset.name,group:tp.dataset.group,mac:tp.dataset.mac,cheese:tp.dataset.cheese,state:tp.dataset.state,px:tp.dataset.px,d5:tp.dataset.d5,c:tp.dataset.c},txt=tp.dataset.share,fn='mac-and-cheese-'+d.name.toLowerCase().replace(/[^a-z0-9]+/g,'-')+'.png',file=null,blob=null;
var ready=(document.fonts?document.fonts.load('600 100px Fraunces'):Promise.resolve()).then(function(){return card(d)}).then(function(b){blob=b;file=new File([b],fn,{type:'image/png'});box.querySelector('img').src=URL.createObjectURL(b);});
box.scrollIntoView({behavior:RM?'auto':'smooth',block:'nearest'});
function native(){return navigator.canShare&&file&&navigator.canShare({files:[file]})}
function win(u){window.open(u,'_blank','noopener,width=640,height=640')}
box.querySelectorAll('[data-to]').forEach(function(b){b.onclick=function(){ready.then(function(){var to=b.dataset.to,full=txt+' '+SITE;
if(to==='instagram'||to==='snapchat'){if(native()){navigator.share({files:[file],text:full}).catch(function(){});return}dl(blob,fn);if(to==='snapchat'){win('https://www.snapchat.com/scan?attachmentUrl='+encodeURIComponent(SITE))}say('Image saved. Post it to '+(to==='instagram'?'Instagram':'Snapchat')+' from your photos.');}
else if(to==='facebook')win('https://www.facebook.com/sharer/sharer.php?u='+encodeURIComponent(SITE));
else if(to==='x')win('https://twitter.com/intent/tweet?text='+encodeURIComponent(txt)+'&url='+encodeURIComponent(SITE));
else if(to==='whatsapp')win('https://wa.me/?text='+encodeURIComponent(full));
else if(to==='save'){dl(blob,fn);say('Image saved.')}
else if(to==='copy'){(navigator.clipboard?navigator.clipboard.writeText(full):Promise.reject()).then(function(){say('Link copied.')},function(){say(full)})}})}});}
document.addEventListener('click',function(ev){var t=ev.target.closest('.tile,.lr,.cppcb');if(t)open(t.dataset.k,t);var p=ev.target.closest('.pt');if(p)open(p.dataset.ks.split(',')[0],p);});
document.querySelectorAll('.pt').forEach(function(p){p.addEventListener('keydown',function(ev){if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();open(p.dataset.ks.split(',')[0],p);}});});
ov.addEventListener('click',function(ev){if(ev.target===ov)close();});
var y0=null;sh.addEventListener('touchstart',function(ev){y0=sh.scrollTop<=0?ev.touches[0].clientY:null},{passive:true});
sh.addEventListener('touchend',function(ev){if(y0!==null&&ev.changedTouches[0].clientY-y0>110&&innerWidth<1000)close();y0=null;});
document.addEventListener('keydown',function(ev){if(ev.key==='/'&&!ev.target.matches('input,textarea')&&!ov.classList.contains('on')){ev.preventDefault();cq.scrollIntoView({block:'center',behavior:RM?'auto':'smooth'});cq.focus({preventScroll:true});render();return;}if(ev.target.matches('input,textarea'))return;
if(ov.classList.contains('on')){if(ev.key==='Escape')close();else if(ev.key==='ArrowRight')step(1);else if(ev.key==='ArrowLeft')step(-1);return;}
var n='1234'.indexOf(ev.key);if(n>=0&&!ev.metaKey&&!ev.ctrlKey){document.querySelectorAll('.f')[n].click();}});
/* data for charts */
var MD={};try{MD=JSON.parse(document.getElementById('mcdata').textContent)}catch(e){}
var SVGNS='http://www.w3.org/2000/svg';
function fmt(v){return v>=1000?v.toLocaleString('en-GB',{maximumFractionDigits:0}):v<20?v.toFixed(4):v.toFixed(2)}
function mdate(iso,y){var d=new Date(iso+'T12:00:00Z');return d.getUTCDate()+' '+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getUTCMonth()]+(y?' '+d.getUTCFullYear():'')}
function hideSec(box,cls){box.hidden=true;var s=box.previousElementSibling;if(s&&s.classList.contains(cls))s.hidden=true;}
function charts(sh,k){
var gp=sh.querySelector('.gp'),sc=sh.querySelector('.shc'),ct=sh.querySelector('.ctc');
var px=(MD.px||{})[k],hs=(MD.hist||{})[k];if(!(hs&&hs.length>=2))hs=null;
if(gp){if(px&&px.length>20){price(gp,px,260,sc,hs);}else{hideSec(gp,'gps');if(sc){if(hs)scoresOnly(sc,hs);else hideSec(sc,'shs');}}}
var cs=(MD.cot||{})[k];if(ct){if(cs&&cs.series&&cs.series.length>2)cot(ct,cs);else hideSec(ct,'cts');}}
/* price and score history share one date window: each day sits in the same place in both charts */
function price(box,all,n,sc,hs){
var R=[['1M',22],['3M',66],['6M',130],['1Y',260]];
box.innerHTML='<div class="rgb" role="group" aria-label="Chart range for price and scores">'+R.map(function(r){return'<button data-n="'+r[1]+'"'+(r[1]===n?' class="on"':'')+'>'+r[0]+'</button>'}).join('')+'</div><div class="pl2"><span><i class="ly"></i>50-day</span><span><i class="lc2"></i>200-day</span></div><div class="pcw"></div>';
box.querySelectorAll('[data-n]').forEach(function(b){b.onclick=function(){var t=sh.scrollTop;price(box,all,+b.dataset.n,sc,hs);sh.scrollTop=t;var nb=box.querySelector('[data-n="'+b.dataset.n+'"]');if(nb)nb.focus({preventScroll:true})}});
var d=all.slice(-n),W=520,H=210,pad=6,vals=[];d.forEach(function(r){[r[1],r[2],r[3]].forEach(function(v){if(v!=null)vals.push(v)})});
var lo=Math.min.apply(0,vals),hi=Math.max.apply(0,vals),sp=(hi-lo)||1;lo-=sp*.06;hi+=sp*.06;
var X=function(i){return(i/(d.length-1))*W},Y=function(v){return pad+(hi-v)/(hi-lo)*(H-pad*2)};
function line(j){var p=[];d.forEach(function(r,i){if(r[j]!=null)p.push(X(i).toFixed(1)+','+Y(r[j]).toFixed(1))});return p.join(' ')}
var last=d[d.length-1],up=last[1]>=d[0][1],col=up?'#4EE3AE':'#FF6A3D';
function ticks(h){var t='';[0,.5,1].forEach(function(f){var i=Math.round(f*(d.length-1));t+='<text x="'+Math.min(W-2,Math.max(2,X(i)))+'" y="'+(h+16)+'" text-anchor="'+(f===0?'start':f===1?'end':'middle')+'">'+mdate(d[i][0],n>130)+'</text>'});return t}
/* scores on the same dates */
var idx={};d.forEach(function(r,i){idx[r[0]]=i});
var sp2=[];if(hs)hs.forEach(function(r){if(idx[r[0]]!=null)sp2.push([idx[r[0]],r[1],r[2]])});
var withScores=!!(sc&&hs);
var gid='pg'+k2();
box.querySelector('.pcw').innerHTML='<svg viewBox="0 0 '+W+' '+(H+(withScores?4:22))+'" class="pc" role="img" aria-label="Price over '+d.length+' trading days with 50-day and 200-day averages"><defs><linearGradient id="'+gid+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+col+'" stop-opacity=".22"/><stop offset="1" stop-color="'+col+'" stop-opacity="0"/></linearGradient></defs>'+
'<g class="gl"><line x1="0" y1="'+(H*.25)+'" x2="'+W+'" y2="'+(H*.25)+'"/><line x1="0" y1="'+(H*.5)+'" x2="'+W+'" y2="'+(H*.5)+'"/><line x1="0" y1="'+(H*.75)+'" x2="'+W+'" y2="'+(H*.75)+'"/></g>'+
'<path d="M0,'+H+' L'+line(1).replace(/ /g,' L')+' L'+W+','+H+' Z" fill="url(#'+gid+')"/>'+
'<polyline points="'+line(3)+'" class="a2"/><polyline points="'+line(2)+'" class="a1"/><polyline points="'+line(1)+'" class="pr" style="stroke:'+col+'"/>'+
'<line class="td" x1="'+W+'" x2="'+W+'" y1="0" y2="'+H+'"/><circle cx="'+X(d.length-1)+'" cy="'+Y(last[1])+'" r="4" fill="'+col+'" stroke="#000" stroke-width="2"/>'+(withScores?'':'<g class="tx">'+ticks(H)+'</g>')+
'<line class="xh" x1="0" x2="0" y1="0" y2="'+H+'" hidden/></svg><div class="tip" hidden></div>';
var yr=all.slice(-252).map(function(r){return r[1]}),hi52=Math.max.apply(0,yr),lo52=Math.min.apply(0,yr),chg=(last[1]/d[0][1]-1)*100;
var stats='<div class="pst"><div><span>Change</span><b class="'+(chg>=0?'u':'d')+'">'+(chg>=0?'+':'−')+Math.abs(chg).toFixed(1)+'%</b></div><div><span>52-week high</span><b>'+fmt(hi52)+'</b></div><div><span>52-week low</span><b>'+fmt(lo52)+'</b></div></div>';
var HS=150,YS=function(v){return HS/2-v*(HS/2-6)/10},bySc={};sp2.forEach(function(p){bySc[p[0]]=p});
if(withScores){
function pl(j){return sp2.map(function(p){return X(p[0]).toFixed(1)+','+YS(p[j]).toFixed(1)}).join(' ')}
var note=sp2.length<2?'<p class="pp ctn">No saved scores for these dates yet.</p>':(sp2.length&&sp2[0][0]>d.length*.1?'<p class="pp ctn">Scores start '+mdate(d[sp2[0][0]][0],true)+'.</p>':'');
sc.innerHTML='<div class="pl2"><span><i class="lm"></i>Mac</span><span><i class="lch"></i>Cheese</span><span class="rt2">Shaded: ±4 and beyond</span></div><svg viewBox="0 0 '+W+' '+(HS+22)+'" class="hc" role="img" aria-label="Mac and Cheese scores on the same dates as the price chart"><rect x="0" y="0" width="'+W+'" height="'+YS(4)+'" class="zl"/><rect x="0" y="'+YS(-4)+'" width="'+W+'" height="'+(HS-YS(-4))+'" class="zs"/>'+
'<line x1="0" x2="'+W+'" y1="'+YS(0)+'" y2="'+YS(0)+'" class="z0"/>'+(sp2.length>1?'<polyline points="'+pl(2)+'" class="hcc"/><polyline points="'+pl(1)+'" class="hcm"/>':'')+
'<line class="td" x1="'+W+'" x2="'+W+'" y1="0" y2="'+HS+'"/><g class="tx">'+ticks(HS)+'</g><line class="xh" x1="0" x2="0" y1="0" y2="'+HS+'" hidden/></svg>'+note+stats;}
else box.insertAdjacentHTML('beforeend',stats);
var svgs=[box.querySelector('svg')];if(withScores)svgs.push(sc.querySelector('svg'));var tip=box.querySelector('.tip');
function show(ev,s){var r=s.getBoundingClientRect(),f=(ev.clientX-r.left)/r.width,i=Math.max(0,Math.min(d.length-1,Math.round(f*(d.length-1)))),x=X(i);
svgs.forEach(function(v){var l=v.querySelector('.xh');l.setAttribute('x1',x);l.setAttribute('x2',x);l.hidden=false});
var p=bySc[i];tip.hidden=false;tip.textContent=mdate(d[i][0],true)+' · '+fmt(d[i][1])+(p?' · Mac '+sn(p[1])+' · Cheese '+sn(p[2]):'');var bw=box.getBoundingClientRect().width,tw=tip.offsetWidth;tip.style.left=Math.max(0,Math.min(bw-tw-18,f*bw-tw/2))+'px';}
function hide(){svgs.forEach(function(v){v.querySelector('.xh').hidden=true});tip.hidden=true}
svgs.forEach(function(s){s.addEventListener('pointermove',function(ev){show(ev,s)});s.addEventListener('pointerleave',hide)});}
var kc=0;function k2(){return ++kc}
function scoresOnly(box,h){
var W=520,H=150,X=function(i){return h.length<2?0:i/(h.length-1)*W},Y=function(v){return H/2-v*(H/2-6)/10};
function pl(j){return h.map(function(r,i){return X(i).toFixed(1)+','+Y(r[j]).toFixed(1)}).join(' ')}
var t='<text x="2" y="'+(H+16)+'">'+mdate(h[0][0])+'</text><text x="'+W+'" y="'+(H+16)+'" text-anchor="end">'+mdate(h[h.length-1][0])+'</text>';
box.innerHTML='<div class="pl2"><span><i class="lm"></i>Mac</span><span><i class="lch"></i>Cheese</span><span class="rt2">Shaded: ±4 and beyond</span></div><svg viewBox="0 0 '+W+' '+(H+22)+'" class="hc" role="img" aria-label="Mac and Cheese scores, last '+h.length+' days"><rect x="0" y="0" width="'+W+'" height="'+(Y(4))+'" class="zl"/><rect x="0" y="'+Y(-4)+'" width="'+W+'" height="'+(H-Y(-4))+'" class="zs"/>'+
'<line x1="0" x2="'+W+'" y1="'+Y(0)+'" y2="'+Y(0)+'" class="z0"/><polyline points="'+pl(2)+'" class="hcc"/><polyline points="'+pl(1)+'" class="hcm"/><g class="tx">'+t+'</g></svg>';}
function cot(box,c){
var s=c.series.slice(-26),m=Math.max.apply(0,s.map(function(r){return Math.abs(r[1])}).concat([1])),W=520,H=110,bw=W/s.length;
var b=s.map(function(r,i){var h=Math.abs(r[1])/m*(H/2-4),y=r[1]>=0?H/2-h:H/2;return'<rect x="'+(i*bw+1.5).toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+(bw-3).toFixed(1)+'" height="'+Math.max(1,h).toFixed(1)+'" rx="2" class="'+(r[1]>=0?'cl2':'cs2')+'"/>'}).join('');
var l=s[s.length-1];
box.innerHTML='<p class="pp ctn">'+c.who+' net, '+c.name+' futures, % of open interest · CFTC weekly</p><svg viewBox="0 0 '+W+' '+(H+20)+'" class="cc2" role="img" aria-label="Net positioning, last '+s.length+' weeks">'+b+'<line x1="0" x2="'+W+'" y1="'+H/2+'" y2="'+H/2+'" class="z0"/><g class="tx"><text x="2" y="'+(H+16)+'">'+mdate(s[0][0])+'</text><text x="'+W+'" y="'+(H+16)+'" text-anchor="end">Latest '+mdate(l[0])+' · '+(l[1]>=0?'+':'−')+Math.abs(l[1]).toFixed(1)+'%</text></g></svg>';}
/* command bar */
var cq=document.getElementById('cq'),cmd=document.getElementById('cmd'),sug=document.getElementById('sug');
var AL={gold:['gold','xau','xauusd','gc'],silver:['silver','xag','xagusd','si'],wti:['wti','oil','crude','usoil','cl'],brent:['brent','ukoil','bz'],sp:['us500','spx','sp500','s&p','spy','es'],ndx:['ustec','ndx','nasdaq','nq','nas100'],dow:['us30','dow','dji','ym','djia'],rut:['us2000','rut','russell','rty'],uk:['uk100','ftse'],de:['de40','dax','ger40','ger30'],eu:['eu50','stoxx','sx5e','eurostoxx'],jp:['jp225','nikkei','nky','n225'],eurusd:['eurusd','eur','euro','fiber'],gbpusd:['gbpusd','gbp','cable','sterling','pound'],usdjpy:['usdjpy','jpy','yen'],audusd:['audusd','aud','aussie'],btc:['bitcoin','btc','xbt','btcusd']};
var FN=[['wirp','Fed odds',['wirp','fed','fed odds','fomc','rates']],['curve','Yield curve',['curve','gy','yields','yield curve','treasuries']],['vol','Volatility',['vol','volatility','vix','skew']],['cot','Positioning',['cot','positioning','cftc']],['wei','World indices',['wei','indices','world indices','world']],['eco','Calendar',['eco','calendar','events','wcal']],['alerts','Alerts',['alrt','alerts','alert']],['news','News',['news','headlines','top']],['assets','Assets',['assets','tiles','all']],['pull','Cheese Pull',['pull','cheese pull','setups','patterns','ideas','chart setups']],['backdrop','Shared backdrop',['backdrop','regime']],['top','The board',['board','home','map']]];
var CH=['gp','hp','chart','graph','price'],DS=['des','detail','details','open'];
function names(){var o={};[].forEach.call(document.querySelectorAll('template[id^="d-"]'),function(t){o[t.id.slice(2)]=t.dataset.name});return o}
var NM=names();
function parse(q){q=q.trim().toLowerCase();if(!q)return[];var toks=q.split(/\s+/),out=[],asset=null,rest=[];
toks.forEach(function(t){var hit=null;for(var k in AL){if(AL[k].indexOf(t)>=0)hit=k}if(hit&&!asset)asset=hit;else rest.push(t)});
if(!asset){for(var k in AL){if(AL[k].some(function(a){return a.indexOf(q)===0})||(NM[k]||'').toLowerCase().indexOf(q)===0)out.push({t:'a',k:k,chart:false})}}
else{var r=rest.join(' '),ch=rest.some(function(t){return CH.indexOf(t)>=0});out.push({t:'a',k:asset,chart:ch});if(!ch)out.push({t:'a',k:asset,chart:true});}
FN.forEach(function(f){if(f[2].some(function(a){return a===q||a.indexOf(q)===0||(q.length>2&&q.indexOf(a)===0)}))out.push({t:'f',id:f[0],n:f[1]})});
return out.slice(0,7)}
var sel=0,res=[];
function render(){res=parse(cq.value);sel=0;if(!res.length){sug.hidden=true;cq.setAttribute('aria-expanded','false');return}
sug.innerHTML=res.map(function(r,i){var lab=r.t==='a'?'<b>'+(NM[r.k]||r.k)+'</b><span>'+(r.chart?'Price chart':'Detail')+'</span>':'<b>'+r.n+'</b><span>Screen</span>';return'<li role="option" id="sg'+i+'" aria-selected="'+(i===sel)+'">'+lab+'</li>'}).join('');
sug.hidden=false;cq.setAttribute('aria-expanded','true');cq.setAttribute('aria-activedescendant','sg0');
[].forEach.call(sug.children,function(li,i){li.onmousedown=function(ev){ev.preventDefault();sel=i;run()}})}
function mark(){[].forEach.call(sug.children,function(li,i){li.setAttribute('aria-selected',i===sel)});cq.setAttribute('aria-activedescendant','sg'+sel)}
function go(id){var el=id==='top'?document.body:document.getElementById(id);if(!el)return;var y=id==='top'?0:el.getBoundingClientRect().top+scrollY-110;scrollTo({top:y,behavior:RM?'auto':'smooth'})}
function run(){var r=res[sel];if(!r){if(cq.value.trim())say('No match. Try an asset such as Gold, or Fed odds, Curve, Calendar.');return}
cq.value='';sug.hidden=true;cq.setAttribute('aria-expanded','false');cq.blur();
if(r.t==='f'){go(r.id);return}open(r.k,cq);if(r.chart){var g=sh.querySelector('.gp');if(g&&!g.hidden)setTimeout(function(){sh.scrollTo({top:g.offsetTop-90,behavior:RM?'auto':'smooth'})},60)}}
cq.addEventListener('input',render);cq.addEventListener('focus',render);cq.addEventListener('blur',function(){setTimeout(function(){sug.hidden=true;cq.setAttribute('aria-expanded','false')},120)});
cq.addEventListener('keydown',function(ev){if(ev.key==='ArrowDown'){ev.preventDefault();if(res.length){sel=(sel+1)%res.length;mark()}}else if(ev.key==='ArrowUp'){ev.preventDefault();if(res.length){sel=(sel-1+res.length)%res.length;mark()}}else if(ev.key==='Escape'){cq.value='';render();cq.blur()}});
cmd.addEventListener('submit',function(ev){ev.preventDefault();if(!res.length)render();run()});
/* function tabs */
var fn=document.getElementById('fn'),fbs=[].slice.call(fn.querySelectorAll('button'));
fbs.forEach(function(b){if(b.dataset.go!=='top'&&!document.getElementById(b.dataset.go))b.hidden=true;b.onclick=function(){go(b.dataset.go)}});
if('IntersectionObserver'in window){var seen={};var fo=new IntersectionObserver(function(es){es.forEach(function(x){seen[x.target.id]=x.isIntersecting});var cur='top';fbs.forEach(function(b){if(b.dataset.go!=='top'&&seen[b.dataset.go])cur=cur==='top'?b.dataset.go:cur});if(scrollY<200)cur='top';fbs.forEach(function(b){b.classList.toggle('on',b.dataset.go===cur)})},{rootMargin:'-120px 0px -55% 0px'});
fbs.forEach(function(b){var el=document.getElementById(b.dataset.go);if(el&&b.dataset.go!=='top')fo.observe(el)});addEventListener('scroll',function(){if(scrollY<200)fbs.forEach(function(b){b.classList.toggle('on',b.dataset.go==='top')})},{passive:true});}
})();
