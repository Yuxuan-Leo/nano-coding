(function () {
  var KEY = 'capstone-theme';
  var html = document.documentElement;
  function apply(day) {
    if (day) html.setAttribute('data-theme', 'day');
    else html.removeAttribute('data-theme');
  }
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  apply(saved === 'day');
  var btn = document.getElementById('themeToggle');
  if (btn) {
    btn.addEventListener('click', function () {
      var day = !html.hasAttribute('data-theme');
      apply(day);
      try { localStorage.setItem(KEY, day ? 'day' : 'night'); } catch (e) {}
    });
  }
})();

(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll('.toc a[href^="#"], .side-pagetoc a[href^="#"]'));
  var sections = links.map(function (a) {
    return document.getElementById(a.getAttribute('href').slice(1));
  }).filter(Boolean);
  if (!links.length || !sections.length) return;

  function setActive(id) {
    links.forEach(function (a) {
      var on = a.getAttribute('href') === '#' + id;
      a.classList.toggle('on', on);
      if (on) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  }

  var lockUntil = 0;

  function update() {
    if (Date.now() < lockUntil) return;
    var offset = window.innerWidth <= 900 ? 110 : 120;
    var current = sections[0].id;
    sections.forEach(function (s) {
      if (s.getBoundingClientRect().top <= offset) current = s.id;
    });
    var atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    if (atBottom) current = sections[sections.length - 1].id;
    setActive(current);
  }

  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  window.addEventListener('hashchange', update);

  links.forEach(function (a) {
    a.addEventListener('click', function () {
      lockUntil = Date.now() + 1200;
      setActive(a.getAttribute('href').slice(1));
    });
  });

  update();
})();
