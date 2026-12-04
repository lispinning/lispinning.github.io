// This web app only reads anonymous public Drive pages. Set Deploy > Web app >
// Execute as Me and Who has access > Anyone. No Drive API or Drive scope is used.
const PICTURES = 'https://drive.google.com/drive/folders/0B-0cqSoUVWDObmFfb2hDN3Rsbmc?resourcekey=0-z_IF7DKQJbI-3VQwrq68HQ';
const YEAR_FOLDER = /^(?:19|20)\d{2}(?:[-–](?:19|20)\d{2})?$/;
const ALPHA = new Intl.Collator('en', {numeric: true, sensitivity: 'base'});

function doGet(request) {
  const callback = request.parameter.callback;
  const jsonp = callback === 'ssgliGalleryLoaded';
  let payload;
  try {
    payload = readGallery(request.parameter);
  } catch (error) {
    console.error(error.message);
    payload = {error: 'Gallery unavailable'};
  }
  const json = JSON.stringify(payload).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
  return ContentService.createTextOutput(jsonp ? 'ssgliGalleryLoaded(' + json + ');' : json)
    .setMimeType(jsonp ? ContentService.MimeType.JAVASCRIPT : ContentService.MimeType.JSON);
}

function readGallery(params) {
  const root = {id: PICTURES.match(/\/folders\/([\w-]+)/)[1], key: resourceKey(PICTURES)};
  const rootChildren = listings([root])[0];
  const published = rootChildren.filter(item => item.type === 'folder' && YEAR_FOLDER.test(item.name));
  published.sort((a, b) => compareNames(b, a));
  const latest = params.view === 'latest';
  let years = published;
  if (params.year !== undefined) {
    years = published.filter(year => year.name === params.year);
    if (!years.length) throw new Error('Unknown gallery year');
  } else if (latest) {
    years = published.slice(0, 1);
  }
  const yearFiles = listings(years);
  const sections = years.map((year, i) => ({
    name: year.name,
    events: yearFiles[i].filter(item => item.type === 'folder').sort(compareNames)
             .map(folder => ({folder, name: folder.name, photos: []}))
  }));
  const descriptions = [];
  function addDescription(section, files) {
    const candidates = files.filter(item => item.type === 'text').sort(compareNames);
    const file = candidates.find(item => item.name.toLowerCase() === 'description.txt') ||
      (candidates.length === 1 ? candidates[0] : null);
    if (file) descriptions.push({section, file});
  }
  sections.forEach((year, i) => addDescription(year, yearFiles[i]));
  const events = [].concat(...sections.map(year => year.events));
  const eventFiles = listings(events.map(event => event.folder));
  events.forEach((event, i) => {
    delete event.folder;
    addDescription(event, eventFiles[i]);
    event.photos = eventFiles[i].filter(f => f.type === 'image').sort(compareNames)
      .map(({id, name, key}) => ({id, name, key}));
  });
  const texts = fetchPages(descriptions.map(item =>
    'https://drive.usercontent.google.com/download?export=download&confirm=t&id=' +
    encodeURIComponent(item.file.id) + keyParam(item.file)), true);
  let descriptionsMissing = false;
  descriptions.forEach(({section}, i) => {
    const text = texts[i].getContentText('UTF-8').replace(/^\uFEFF/, '').trim();
    if (texts[i].getResponseCode() === 200 && !/^\s*(?:<!doctype|<html)/i.test(text)) {
      section.description = text;
    } else {
      descriptionsMissing = true;
    }
  });
  const result = {years: sections};
  if (descriptionsMissing) result.descriptionsMissing = true;
  if (latest) result.yearNames = published.map(year => year.name);
  return result;
}

function listings(folders) {
  const results = folders.map(() => []);
  let queue = folders.map((f, i) => ({
    index: i, url: 'https://drive.google.com/embeddedfolderview?id=' + encodeURIComponent(f.id) + keyParam(f)
  }));
  const visited = new Set();
  while (queue.length) {
    const batch = queue;
    queue = [];
    for (const job of batch) {
      if (visited.has(job.url)) throw new Error('Repeated Drive listing page');
      visited.add(job.url);
    }
    const responses = fetchPages(batch.map(job => job.url));
    responses.forEach((response, i) => {
      const job = batch[i];
      const html = response.getContentText('UTF-8');
      if (!html.includes('class="flip-entries"')) throw new Error('Drive folder listing unavailable');
      for (const entry of html.split('class="flip-entry"').slice(1)) {
        const id = entry.match(/\bid="entry-([\w-]+)"/);
        const href = entry.match(/<a\b[^>]*\bhref="([^"]+)"/);
        const title = entry.match(/class="flip-entry-title">([\s\S]*?)<\/div>/);
        if (!id || !href || !title) throw new Error('Unrecognized Drive listing');
        const name = unescapeHtml(title[1]);
        const url = unescapeHtml(href[1]);
        let type;
        if (url.includes('/drive/folders/')) type = 'folder';
        else if (/\.txt$/i.test(name)) type = 'text';
        else if (/(?:\/type\/image\/|alt="[^"]*\bImage")/i.test(entry)) type = 'image';
        if (type) results[job.index].push({id: id[1], name, key: resourceKey(url), type});
      }
      const nextLink = (html.match(/<(?:link|a)\b[^>]*\brel="next"[^>]*>/i) || [])[0];
      if (nextLink) {
        const match = nextLink.match(/\bhref="([^"]+)"/);
        if (!match) throw new Error('Unrecognized Drive continuation');
        let url = unescapeHtml(match[1]);
        if (url.startsWith('?')) url = 'https://drive.google.com/embeddedfolderview' + url;
        if (url.startsWith('/embeddedfolderview?')) url = 'https://drive.google.com' + url;
        if (!url.startsWith('https://drive.google.com/embeddedfolderview?')) throw new Error('Unexpected Drive continuation');
        queue.push({index: job.index, url});
      }
    });
  }
  return results;
}

function fetchPages(urls, optional = false) {
  const result = [];
  for (let start = 0; start < urls.length; start += 16) {
    const requests = urls.slice(start, start + 16).map(url => ({url, muteHttpExceptions: true, headers: {'Accept-Language': 'en'}}));
    const responses = UrlFetchApp.fetchAll(requests);
    responses.forEach(response => {
      if (!optional && response.getResponseCode() !== 200) throw new Error('Public Drive request failed: HTTP ' + response.getResponseCode());
      result.push(response);
    });
  }
  return result;
}

function resourceKey(url) {
  return (url.match(/[?&]resourcekey=([\w-]+)/i) || [])[1] || '';
}

function keyParam(file) {
  return file.key ? '&resourcekey=' + encodeURIComponent(file.key) : '';
}

function compareNames(a, b) {
  return ALPHA.compare(a.name, b.name) || a.id.localeCompare(b.id);
}

function unescapeHtml(text) {
  const named = {amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0'};
  return text.replace(/&(amp|lt|gt|quot|apos|nbsp|#\d+|#x[\da-f]+);/gi, (all, ref) => {
    if (!ref.startsWith('#')) return named[ref.toLowerCase()];
    const code = ref[1].toLowerCase() === 'x' ? parseInt(ref.slice(2), 16) : Number(ref.slice(1));
    return code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : all;
  });
}
