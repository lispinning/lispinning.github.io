// Public, read-only Google Apps Script web app for the guild's Pictures folder.
const galleryFeed = 'https://script.google.com/macros/s/AKfycbxQKQ3UOKgDWYNiORTMoR-RZ755_HlulxYlpupU9L-1BqkkC94utPr_9q_MW69anQHU1g/exec';
const gallery = document.querySelector('#drive-gallery');

async function loadGallery() {
  const request = new AbortController();
  const timeout = setTimeout(() => request.abort(), 45000);
  try {
    const response = await fetch(galleryFeed, { credentials: 'omit', signal: request.signal });
    if (!response.ok) throw new Error('Google returned HTTP ' + response.status);
    const payload = await response.json();
    if (!Array.isArray(payload?.years)) throw new Error('Google returned no gallery data');
    return payload;
  } finally {
    clearTimeout(timeout);
  }
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function addDescription(section, text = '') {
  for (const paragraph of text.trim().split(/\n\s*\n/)) {
    if (!paragraph) continue;
    const p = element('p');
    for (const part of paragraph.split(/(https?:\/\/[^\s<>"']+)/gi)) {
      if (/^https?:\/\//i.test(part)) {
        const url = part.replace(/[.,;!?)]+$/, '');
        const link = element('a', url);
        link.href = url;
        p.append(link, part.slice(url.length));
      } else {
        p.append(part);
      }
    }
    section.append(p);
  }
}

function imageUrl(file, width) {
  const url = new URL('https://drive.google.com/thumbnail');
  url.searchParams.set('id', file.id);
  url.searchParams.set('sz', 'w' + width);
  if (file.key) url.searchParams.set('resourcekey', file.key);
  return url.href;
}

function renderGallery(years) {
  const jump = gallery.querySelector('.gallery-jump');
  const links = document.createDocumentFragment();
  const sections = document.createDocumentFragment();
  const photos = [];
  for (const year of years) {
    const slug = year.name.replace('–', '-');
    const section = element('section');
    section.id = 'gallery-' + slug;
    const h2 = element('h2', year.name);
    h2.id = 'year-' + slug;
    section.setAttribute('aria-labelledby', h2.id);
    section.append(h2);
    addDescription(section, year.description);
    const link = element('a', year.name);
    link.href = '#' + section.id;
    links.append(link);
    for (const event of year.events) {
      section.append(element('h3', event.name));
      addDescription(section, event.description);
      const grid = element('div');
      grid.className = 'gallery-grid';
      for (const file of event.photos) {
        const a = element('a');
        a.href = imageUrl(file, 4096);
        photos.push(a);
        a.setAttribute('aria-label', 'Open photo ' + photos.length);
        const flickr = /^flickr-(\d+)\./i.exec(file.name);
        if (flickr) a.dataset.source = 'https://www.flickr.com/photos/purlingswine/' + flickr[1] + '/';
        const img = element('img');
        img.alt = '';
        img.loading = 'lazy';
        img.decoding = 'async';
        img.src = imageUrl(file, 640);
        a.append(img);
        grid.append(a);
      }
      if (grid.childElementCount) section.append(grid);
    }
    sections.append(section);
  }
  jump.replaceChildren(links);
  gallery.querySelector('#gallery-years').replaceChildren(sections);
  jump.hidden = !years.length;
  if (typeof enableViewer === 'function') enableViewer(photos);
  if (location.hash.startsWith('#gallery-')) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

async function startGallery() {
  const status = gallery.querySelector('#gallery-status');
  const fallback = gallery.querySelector('#gallery-fallback');
  const retry = gallery.querySelector('#gallery-retry');
  retry.hidden = true;
  status.hidden = false;
  status.textContent = 'Loading photos…';
  let payload;
  try {
    payload = await loadGallery();
  } catch {
    status.textContent = 'Trying Google Drive again…';
    await new Promise(resolve => setTimeout(resolve, 1000));
    try {
      payload = await loadGallery();
    } catch (error) {
      console.warn('Gallery request failed', error);
      status.textContent = 'The gallery could not load from Google Drive.';
      retry.hidden = false;
      return;
    }
  }
  try {
    const { years, descriptionsMissing } = payload;
    renderGallery(years);
    if (descriptionsMissing) status.textContent = 'Some folder descriptions could not be loaded.';
    else if (!years.length) status.textContent = 'There are no published albums yet.';
    else status.hidden = true;
    fallback.hidden = !descriptionsMissing && years.length > 0;
  } catch (error) {
    console.warn('Gallery display failed', error);
    status.textContent = 'The photos could not be displayed.';
    retry.hidden = false;
  }
}

gallery.querySelector('#gallery-retry').addEventListener('click', startGallery);
startGallery();
