/* Header navigation: a conventional dropdown (hover, click or keyboard) and a mobile menu button. */
(function () {
  var nav = document.querySelector('.site-header .nav');
  if (!nav) return;
  var links = nav.querySelector('.nav-links');
  var dropdowns = nav.querySelectorAll('.dropdown');

  function closeAll(except) {
    dropdowns.forEach(function (d) {
      if (d !== except) { d.classList.remove('open'); var b = d.querySelector('.dd-toggle'); if (b) b.setAttribute('aria-expanded', 'false'); }
    });
  }

  dropdowns.forEach(function (d) {
    var a = d.querySelector(':scope > a');
    var panel = d.querySelector('.dropdown-panel');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'dd-toggle';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-label', 'Show ' + a.textContent.trim() + ' pages');
    btn.innerHTML = '<svg width="10" height="6" viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    a.insertAdjacentElement('afterend', btn);
    if (panel) panel.setAttribute('role', 'group');
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = !d.classList.contains('open');
      closeAll(d);
      d.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });

  document.addEventListener('click', function (e) { if (!nav.contains(e.target)) closeAll(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { closeAll(); toggleMenu(false); }
  });

  /* Mobile menu button */
  var menuBtn = document.createElement('button');
  menuBtn.type = 'button';
  menuBtn.className = 'nav-toggle';
  menuBtn.setAttribute('aria-label', 'Menu');
  menuBtn.setAttribute('aria-expanded', 'false');
  menuBtn.innerHTML = '<span></span><span></span><span></span>';
  var cta = nav.querySelector('.nav-cta');
  if (cta) cta.appendChild(menuBtn); else nav.appendChild(menuBtn);
  function toggleMenu(force) {
    var open = typeof force === 'boolean' ? force : !nav.classList.contains('menu-open');
    nav.classList.toggle('menu-open', open);
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  menuBtn.addEventListener('click', function () { toggleMenu(); });
})();
