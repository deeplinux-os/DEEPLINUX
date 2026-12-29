// DEEPLINUX — tool search and filters (no dependencies)
(function () {
  var q = document.getElementById('q');
  var filters = document.getElementById('filters');
  var cards = Array.prototype.slice.call(document.querySelectorAll('#tools .tool-card'));
  var shown = document.getElementById('shown');
  var empty = document.getElementById('empty');
  if (!cards.length) return;
  var state = { cat: 'all', text: '' };

  function apply() {
    var n = 0;
    cards.forEach(function (c) {
      var okCat = state.cat === 'all' || c.dataset.cat === state.cat;
      var okText = !state.text || c.dataset.name.toLowerCase().indexOf(state.text) !== -1;
      var show = okCat && okText;
      c.style.display = show ? '' : 'none';
      if (show) n++;
    });
    if (shown) shown.textContent = n;
    if (empty) empty.hidden = n !== 0;
  }

  if (q) q.addEventListener('input', function () {
    state.text = q.value.trim().toLowerCase();
    apply();
  });

  if (filters) filters.addEventListener('click', function (ev) {
    var b = ev.target.closest('.chip-btn');
    if (!b) return;
    filters.querySelectorAll('.chip-btn').forEach(function (x) { x.classList.remove('on'); });
    b.classList.add('on');
    state.cat = b.dataset.f;
    apply();
  });

  var burger = document.querySelector('.burger');
  var nav = document.querySelector('.nav');
  if (burger && nav) burger.addEventListener('click', function () { nav.classList.toggle('open'); });
})();
