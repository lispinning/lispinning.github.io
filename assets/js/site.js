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

function enableViewer() {
  const root = document.querySelector('#drive-gallery') || document.querySelector('.gallery-body');
  if (!root || typeof HTMLDialogElement === 'undefined' || document.querySelector('dialog.viewer')) return;
  const viewer = document.createElement('dialog');
  viewer.className = 'viewer';
  viewer.setAttribute('aria-label', 'Gallery photo');
  viewer.innerHTML = '<div class="viewer-top"><span class="viewer-count" aria-live="polite"></span><a class="viewer-credit" hidden>Photo by ann on Flickr</a><button type="button" class="viewer-close">Close</button></div><div class="viewer-image"></div><div class="viewer-controls"><button type="button" class="previous">Previous</button><button type="button" class="next">Next</button></div>';
  document.body.append(viewer);
  const credit = viewer.querySelector('.viewer-credit');
  const stage = viewer.querySelector('.viewer-image');
  let photos = [];
  let selected;
  function updateCount() {
    viewer.querySelector('.viewer-count').textContent = (photos.indexOf(selected) + 1) + ' of ' + photos.length;
  }
  function refresh() {
    photos = [...root.querySelectorAll('.gallery-grid a')];
    photos.forEach((link, index) => link.setAttribute('aria-label', 'Open photo ' + (index + 1)));
    if (viewer.open) updateCount();
  }
  root.addEventListener('galleryupdate', refresh);
  refresh();

  function show(photo) {
    selected = photo;
    const image = new Image();
    image.alt = '';
    image.hidden = true;
    const message = document.createElement('span');
    message.textContent = 'Loading photo…';
    message.setAttribute('role', 'status');
    // Each selection owns its image and message, even if requests finish out of order.
    stage.replaceChildren(message, image);
    image.addEventListener('load', () => {
      message.remove();
      image.hidden = false;
    }, { once: true });
    image.addEventListener('error', () => {
      message.textContent = 'This photo could not be loaded.';
    }, { once: true });
    image.src = photo.href;
    credit.hidden = !photo.dataset.source;
    if (photo.dataset.source) credit.href = photo.dataset.source;
    else credit.removeAttribute('href');
    updateCount();
  }
  function step(delta) {
    const index = (photos.indexOf(selected) + delta + photos.length) % photos.length;
    show(photos[index]);
  }
  root.addEventListener('click', event => {
    const link = event.target.closest('.gallery-grid a');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (!photos.includes(link)) refresh();
    event.preventDefault();
    show(link);
    viewer.showModal();
  });
  viewer.querySelector('.viewer-close').addEventListener('click', () => viewer.close());
  viewer.querySelector('.previous').addEventListener('click', () => step(-1));
  viewer.querySelector('.next').addEventListener('click', () => step(1));
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') step(-1);
    if (event.key === 'ArrowRight') step(1);
  });
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
}

enableViewer();
