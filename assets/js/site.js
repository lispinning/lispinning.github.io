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

function enableViewer(photos) {
  if (!photos.length || typeof HTMLDialogElement === 'undefined') return;
  const viewer = document.createElement('dialog');
  viewer.className = 'viewer';
  viewer.setAttribute('aria-label', 'Gallery photo');
  viewer.innerHTML = '<div class="viewer-top"><span class="viewer-count" aria-live="polite"></span><a class="viewer-credit" hidden>Photo by ann on Flickr</a><button type="button" class="viewer-close">Close</button></div><div class="viewer-image"></div><div class="viewer-controls"><button type="button" class="previous">Previous</button><button type="button" class="next">Next</button></div>';
  document.body.append(viewer);
  const credit = viewer.querySelector('.viewer-credit');
  const stage = viewer.querySelector('.viewer-image');
  let selected = 0;
  function show(index) {
    selected = (index + photos.length) % photos.length;
    const photo = photos[selected];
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

enableViewer([...document.querySelectorAll('.gallery-grid a')]);
