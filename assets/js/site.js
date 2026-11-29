const menu = document.querySelector('#menu-toggle');
const nav = document.querySelector('#site-nav');
menu.hidden = false;
document.documentElement.classList.add('js');

function setMenu(open) {
  menu.setAttribute('aria-expanded', String(open));
  nav.classList.toggle('open', open);
}
menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') === 'false'));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('open')) {
    setMenu(false);
    menu.focus();
  }
});

function openResourceAtHash() {
  const section = document.getElementById(location.hash.slice(1));
  if (section instanceof HTMLDetailsElement) section.open = true;
}
openResourceAtHash();
window.addEventListener('hashchange', openResourceAtHash);
document.querySelectorAll('a[href^="#"]').forEach(link => link.addEventListener('click', () => {
  if (link.hash === location.hash) openResourceAtHash();
}));

const photos = [...document.querySelectorAll('.gallery-grid a')];
if (photos.length && typeof HTMLDialogElement !== 'undefined') {
  const viewer = document.createElement('dialog');
  viewer.className = 'viewer';
  viewer.setAttribute('aria-label', 'Gallery photo');
  viewer.innerHTML = '<div class="viewer-top"><span class="viewer-count"></span><button type="button" class="viewer-close">Close</button></div><img alt=""><div class="viewer-controls"><button type="button" class="previous">Previous</button><p aria-live="polite"></p><button type="button" class="next">Next</button></div>';
  document.body.append(viewer);
  let selected = 0;
  function show(index) {
    selected = (index + photos.length) % photos.length;
    const photo = photos[selected].querySelector('img');
    const large = viewer.querySelector('img');
    large.src = photos[selected].href;
    large.alt = photo.alt;
    viewer.querySelector('p').textContent = photo.alt;
    viewer.querySelector('.viewer-count').textContent = (selected + 1) + ' of ' + photos.length;
  }
  photos.forEach((link, index) => link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(index);
    viewer.showModal();
  }));
  viewer.querySelector('.viewer-close').addEventListener('click', () => viewer.close());
  viewer.querySelector('.previous').addEventListener('click', () => show(selected - 1));
  viewer.querySelector('.next').addEventListener('click', () => show(selected + 1));
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') show(selected - 1);
    if (event.key === 'ArrowRight') show(selected + 1);
  });
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
}
