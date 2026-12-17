(function(){
  function init(){
    var f=[].slice.call(document.querySelectorAll('footer')).filter(function(el){var h=el.querySelector('h2');return h&&/^\s*say\b/i.test(h.textContent)})[0];
    if(!f||f.classList.contains('hc-contact'))return;
    f.classList.add('hc-contact');
    var ink=document.createElement('div');ink.className='hc-ink';ink.setAttribute('aria-hidden','true');f.insertBefore(ink,f.firstChild);
    f.addEventListener('click',function(e){
      if(e.target.closest('a,button,input,textarea'))return;
      var r=f.getBoundingClientRect(),s=document.createElement('i');
      s.className='hc-stamp';s.style.left=(e.clientX-r.left)+'px';s.style.top=(e.clientY-r.top)+'px';
      s.style.setProperty('--r',(Math.random()*24-12).toFixed(1)+'deg');
      ink.appendChild(s);if(ink.children.length>60)ink.removeChild(ink.firstChild);
    });
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
