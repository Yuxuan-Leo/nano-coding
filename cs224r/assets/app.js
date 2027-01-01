(function () {
  'use strict';

  var root = document.documentElement;
  var themeKey = 'cs224r-theme';

  function applyTheme(theme) {
    root.dataset.theme = theme;
    try { localStorage.setItem(themeKey, theme); } catch (e) {}
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.setAttribute('aria-label', theme === 'dark' ? '切换到浅色模式' : '切换到深色模式');
    });
  }

  document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      applyTheme(root.dataset.theme === 'dark' ? 'light' : 'dark');
    });
  });
  applyTheme(root.dataset.theme || 'light');

  /* ---------- mobile sidebar ---------- */
  var menuBtn = document.querySelector('[data-menu-toggle]');
  var scrim = document.querySelector('.nav-scrim');
  function closeNav() {
    document.body.classList.remove('nav-open');
    if (menuBtn) menuBtn.setAttribute('aria-expanded', 'false');
  }
  if (menuBtn) {
    menuBtn.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      menuBtn.setAttribute('aria-expanded', String(open));
    });
  }
  if (scrim) scrim.addEventListener('click', closeNav);
  document.querySelectorAll('.sidebar a').forEach(function (a) {
    a.addEventListener('click', closeNav);
  });

  /* ---------- reading progress + active toc ---------- */
  var progress = document.querySelector('.reading-progress');
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.page-toc a[data-toc]'));
  var sections = tocLinks.map(function (a) { return document.getElementById(a.dataset.toc); }).filter(Boolean);
  var ticking = false;

  function getActiveSection() {
    if (!sections.length) return null;
    var active = sections[0];
    for (var i = 0; i < sections.length; i++) {
      if (sections[i].getBoundingClientRect().top <= 140) active = sections[i];
    }
    return active;
  }

  function updateOnScroll() {
    if (progress) {
      var doc = document.documentElement;
      var max = doc.scrollHeight - doc.clientHeight;
      var pct = max > 0 ? (doc.scrollTop / max) * 100 : 0;
      progress.style.width = Math.max(0, Math.min(100, pct)) + '%';
    }
    if (tocLinks.length) {
      var active = getActiveSection();
      tocLinks.forEach(function (a) {
        a.classList.toggle('active', !!active && a.dataset.toc === active.id);
      });
    }
    ticking = false;
  }

  function requestUpdate() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(updateOnScroll);
  }

  window.addEventListener('scroll', requestUpdate, { passive: true });
  window.addEventListener('resize', requestUpdate);
  updateOnScroll();

  /* ---------- search ---------- */
  var dialog = document.getElementById('search-dialog');
  var input = document.getElementById('search-input');
  var results = document.getElementById('search-results');
  var searchItems = Array.prototype.slice.call(document.querySelectorAll('[data-searchable]')).map(function (el) {
    var text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
    var section = el.closest('section[id]');
    var target = el.dataset.searchTarget || (section ? section.id : '');
    var h2 = section ? section.querySelector('h2') : null;
    var title = el.dataset.searchTitle || (h2 ? h2.innerText.replace(/\s+/g, ' ').trim() : '15 SFT');
    return {
      el: el,
      text: text,
      title: title,
      kind: el.dataset.searchKind || '正文',
      target: target || el.id || ''
    };
  }).filter(function (item) { return item.text; });

  function renderSearch(query) {
    if (!results) return;
    results.innerHTML = '';
    var q = query.trim().toLowerCase();
    if (!q) {
      var help = document.createElement('p');
      help.className = 'search-help';
      help.textContent = '输入中文、英文术语或时间戳，例如：RLHF、DPO、偏好数据、41:32。';
      results.appendChild(help);
      return;
    }
    var matches = searchItems.filter(function (item) {
      return item.text.toLowerCase().indexOf(q) !== -1;
    }).slice(0, 16);

    if (!matches.length) {
      var empty = document.createElement('p');
      empty.className = 'search-help';
      empty.textContent = '没有找到匹配内容。试试更短的关键词。';
      results.appendChild(empty);
      return;
    }

    matches.forEach(function (item) {
      var a = document.createElement('a');
      a.className = 'search-result';
      a.href = item.target ? '#' + item.target : '#main';
      var small = document.createElement('small');
      small.textContent = item.kind;
      var strong = document.createElement('strong');
      strong.textContent = item.title;
      var p = document.createElement('p');
      var idx = item.text.toLowerCase().indexOf(q);
      var start = Math.max(0, idx - 32);
      var snippet = item.text.slice(start, start + 110);
      p.textContent = (start > 0 ? '…' : '') + snippet + (start + 110 < item.text.length ? '…' : '');
      a.appendChild(small);
      a.appendChild(strong);
      a.appendChild(p);
      a.addEventListener('click', function () {
        if (dialog && dialog.open) dialog.close();
      });
      results.appendChild(a);
    });
  }

  function openSearch() {
    if (!dialog) return;
    if (!dialog.open) dialog.showModal();
    if (input) {
      input.focus();
      input.select();
      renderSearch(input.value);
    }
  }

  document.querySelectorAll('[data-search-open]').forEach(function (trigger) {
    trigger.addEventListener('click', function (e) {
      e.preventDefault();
      openSearch();
    });
  });
  if (dialog) {
    dialog.addEventListener('click', function (e) {
      if (e.target === dialog) dialog.close();
    });
    var closeBtn = dialog.querySelector('[data-search-close]');
    if (closeBtn) closeBtn.addEventListener('click', function () { dialog.close(); });
  }
  if (input) {
    input.addEventListener('input', function () { renderSearch(input.value); });
  }
  document.addEventListener('keydown', function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openSearch();
    }
  });
})();

/* ---------- embedded iframe auto-height + theme sync ---------- */
(function () {
  var frames = document.querySelectorAll("iframe[data-autoheight]");
  if (!frames.length) return;

  function syncThemeTo(frame) {
    try {
      var d = frame.contentDocument;
      if (d && d.documentElement) {
        d.documentElement.setAttribute(
          "data-theme",
          document.documentElement.getAttribute("data-theme") || "light"
        );
      }
    } catch (e) {}
  }

  function syncAllThemes() {
    Array.prototype.forEach.call(frames, syncThemeTo);
  }

  function fit(frame) {
    try {
      var d = frame.contentDocument;
      if (!d || !d.documentElement) return;
      var h = d.documentElement.scrollHeight;
      if (h > 0) frame.style.height = h + "px";
    } catch (e) {}
  }

  function init(frame) {
    syncThemeTo(frame);
    fit(frame);
    try {
      var d = frame.contentDocument;
      if (window.ResizeObserver && d && d.body) {
        new ResizeObserver(function () { fit(frame); }).observe(d.body);
      }
    } catch (e) {}
  }

  Array.prototype.forEach.call(frames, function (frame) {
    frame.addEventListener("load", function () { init(frame); });
    try {
      if (frame.contentDocument && frame.contentDocument.readyState === "complete") {
        init(frame);
      }
    } catch (e) {}
  });
  window.addEventListener("resize", function () {
    Array.prototype.forEach.call(frames, fit);
  });
  new MutationObserver(syncAllThemes).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"]
  });
  syncAllThemes();
})();
