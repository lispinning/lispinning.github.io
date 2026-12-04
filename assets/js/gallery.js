// Public, read-only Google Apps Script web app for the guild's Pictures folder.
const galleryFeed = 'https://script.google.com/macros/s/AKfycbxQKQ3UOKgDWYNiORTMoR-RZ755_HlulxYlpupU9L-1BqkkC94utPr_9q_MW69anQHU1g/exec';
const gallery = document.querySelector('#drive-gallery');
const fallback = gallery.querySelector('#gallery-fallback');
const failures = new Set();

function recordFailure(key, failed) {
  if (failed) failures.add(key);
  else failures.delete(key);
  fallback.hidden = failures.size === 0;
}

function trackPhoto(event) {
  const image = event.target;
  if (image instanceof HTMLImageElement && image.matches('.gallery-grid img, .viewer-image img')) {
    recordFailure(image.currentSrc || image.src, event.type === 'error');
  }
}
document.addEventListener('load', trackPhoto, true);
document.addEventListener('error', trackPhoto, true);

async function requestGallery(params) {
  const url = new URL(galleryFeed);
  url.search = new URLSearchParams(params);
  const request = new AbortController();
  const timeout = setTimeout(() => request.abort(), 45000);
  try {
    const response = await fetch(url, { credentials: 'omit', signal: request.signal });
    if (!response.ok) throw new Error('Google returned HTTP ' + response.status);
    const payload = await response.json();
    if (!Array.isArray(payload?.years)) throw new Error('Google returned no gallery data');
    return payload;
  } finally {
    clearTimeout(timeout);
  }
}

async function loadGallery(params, onRetry) {
  try {
    return await requestGallery(params);
  } catch {
    onRetry?.();
    await new Promise(resolve => setTimeout(resolve, 1000));
    return requestGallery(params);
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

function renderYear(body, year) {
  const section = document.createDocumentFragment();
  let count = 0;
  addDescription(section, year.description);
  for (const event of year.events) {
    section.append(element('h3', event.name));
    addDescription(section, event.description);
    const grid = element('div');
    grid.className = 'gallery-grid';
    for (const file of event.photos) {
      const a = element('a');
      a.href = imageUrl(file, 4096);
      a.setAttribute('aria-label', 'Open photo ' + (++count));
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
  body.replaceChildren(section);
}

function renderGallery(payload) {
  const jump = gallery.querySelector('.gallery-jump');
  const sections = document.createDocumentFragment();
  const links = document.createDocumentFragment();
  const years = new Map(payload.years.map(year => [year.name, year]));
  const names = payload.yearNames ?? [...years.keys()];
  const bodies = new Map();
  const pending = [];

  for (const name of names) {
    const slug = name.replace('–', '-');
    const section = element('section');
    section.id = 'gallery-' + slug;
    section.dataset.year = name;
    const heading = element('h2', name);
    heading.id = 'year-' + slug;
    section.setAttribute('aria-labelledby', heading.id);
    const body = element('div');
    section.append(heading, body);
    sections.append(section);
    bodies.set(name, body);
    const link = element('a', name);
    link.href = '#' + section.id;
    links.append(link);

    if (years.has(name)) renderYear(body, years.get(name));
    else {
      body.append(element('p', 'Loading photos…'));
      pending.push(name);
    }
  }

  gallery.querySelector('#gallery-years').replaceChildren(sections);
  jump.replaceChildren(links);
  jump.hidden = !names.length;
  gallery.dispatchEvent(new Event('galleryupdate', { bubbles: true }));
  const hashSection = () => document.getElementById(location.hash.slice(1));
  if (location.hash.startsWith('#gallery-')) hashSection()?.scrollIntoView();

  async function fillYear(name) {
    const body = bodies.get(name);
    try {
      const response = await loadGallery({ year: name });
      const year = response.years.find(item => item.name === name);
      if (!year) throw new Error('Missing year ' + name);
      renderYear(body, year);
      if (response.descriptionsMissing) body.append(element('p', 'Some folder descriptions could not be loaded.'));
      gallery.dispatchEvent(new Event('galleryupdate', { bubbles: true }));
    } catch (error) {
      recordFailure(name, true);
      console.warn('Gallery year failed', name, error);
      const retry = element('button', 'Try again');
      retry.type = 'button';
      retry.className = 'button';
      retry.setAttribute('aria-label', 'Try loading ' + name + ' again');
      retry.addEventListener('click', () => {
        recordFailure(name, false);
        body.replaceChildren(element('p', 'Loading photos…'));
        pending.unshift(name);
        pump();
      });
      body.replaceChildren(element('p', 'Photos for ' + name + ' could not load.'), retry);
    }
  }

  let active = 0;
  function pump() {
    while (active < 2 && pending.length) {
      const priority = pending.indexOf(hashSection()?.dataset.year);
      const [name] = pending.splice(Math.max(priority, 0), 1);
      active++;
      fillYear(name).finally(() => {
        active--;
        pump();
      });
    }
  }
  pump();
  return names.length;
}

async function startGallery() {
  const status = gallery.querySelector('#gallery-status');
  recordFailure('gallery', false);
  const retry = gallery.querySelector('#gallery-retry');
  retry.hidden = true;
  status.hidden = false;
  status.textContent = 'Loading photos…';
  try {
    const payload = await loadGallery({ view: 'latest' }, () => {
      status.textContent = 'Trying Google Drive again…';
    });
    const count = renderGallery(payload);
    if (payload.descriptionsMissing) status.textContent = 'Some folder descriptions could not be loaded.';
    else if (!count) status.textContent = 'There are no published albums yet.';
    else status.hidden = true;
  } catch (error) {
    recordFailure('gallery', true);
    console.warn('Gallery request failed', error);
    status.textContent = 'The gallery could not load from Google Drive.';
    retry.hidden = false;
  }
}

gallery.querySelector('#gallery-retry').addEventListener('click', startGallery);
startGallery();
