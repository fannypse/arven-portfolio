(function(){
var $=function(i){return document.getElementById(i)},
frames=[].slice.call(document.querySelectorAll('.frame')),
prog=$('prog'),hg=document.querySelector('.hg'),track=$('track'),
reduce=matchMedia('(prefers-reduced-motion:reduce)').matches,ticking=false;
function clamp(v){return Math.max(0,Math.min(1,v))}
function update(){
  var vh=innerHeight,max=document.documentElement.scrollHeight-vh;
  prog.style.transform='scaleX('+(max>0?scrollY/max:0)+')';
  frames.forEach(function(f){var r=f.getBoundingClientRect();f.style.setProperty('--p',clamp((vh-r.top)/(vh*.75)).toFixed(3))});
  if(hg&&!reduce){
    var r=hg.getBoundingClientRect(),p=clamp(-r.top/(r.height-vh)),dist=Math.max(0,track.scrollWidth-innerWidth);
    track.style.transform='translate3d('+(-p*dist)+'px,0,0)';
  }
  ticking=false;
}
// La hauteur de défilement suit le nombre de photos de la galerie.
function size(){if(hg&&!reduce)hg.style.height=(innerHeight+Math.max(0,track.scrollWidth-innerWidth)*1.2)+'px';update()}
addEventListener('scroll',function(){if(!ticking){ticking=true;requestAnimationFrame(update)}},{passive:true});
addEventListener('resize',size);addEventListener('load',size);
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.15});
document.querySelectorAll('.rv').forEach(function(el){io.observe(el)});

// Visionneuse
var lb=$('lb'),zooms=[].slice.call(document.querySelectorAll('.zoom')),cur=0;
if(lb&&zooms.length){
  var img=lb.querySelector('img'),cap=lb.querySelector('p');
  var show=function(i){cur=(i+zooms.length)%zooms.length;var s=zooms[cur].querySelector('img');img.src=s.src;img.alt=s.alt;cap.textContent=zooms[cur].dataset.cap||''};
  zooms.forEach(function(z,i){z.addEventListener('click',function(){show(i);lb.showModal()})});
  $('lbx').onclick=function(){lb.close()};
  $('lbp').onclick=function(){show(cur-1)};
  $('lbn').onclick=function(){show(cur+1)};
  img.onclick=function(){lb.close()};
  lb.addEventListener('keydown',function(e){if(e.key==='ArrowLeft')show(cur-1);if(e.key==='ArrowRight')show(cur+1)});
}

// Formulaire : le message de réussite ne s'affiche que si l'envoi est confirmé.
var cf=$('cf');
if(cf)cf.addEventListener('submit',function(e){
  e.preventDefault();
  var b=$('send'),err=$('err');b.disabled=true;err.hidden=true;
  fetch(cf.action.replace('formsubmit.co/','formsubmit.co/ajax/'),{method:'POST',headers:{Accept:'application/json'},body:new FormData(cf)})
  .then(function(r){return r.json().then(function(d){if(!r.ok||String(d.success)!=='true')throw 0})})
  .then(function(){cf.reset();b.hidden=true;$('ok').hidden=false})
  .catch(function(){b.disabled=false;err.hidden=false});
});
size();
})();
