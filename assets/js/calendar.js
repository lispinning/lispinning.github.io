/* Both the banner and the agenda read the same locally cached calendar. */
(() => {
  const events = window.guildCalendarEvents;

  const zone = 'America/New_York';
  const format = options => new Intl.DateTimeFormat('en-US', {timeZone: zone, ...options});
  const fullDate = format({weekday: 'short', month: 'long', day: 'numeric', year: 'numeric'});
  const shortDate = format({month: 'short', day: 'numeric'});
  const shortMonth = format({month: 'short'});
  const day = format({day: 'numeric'});
  const hour = format({hour: 'numeric', minute: '2-digit'});
  const localDate = new Intl.DateTimeFormat('sv-SE', {timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit'});
  const banner = document.getElementById('next-event');
  const agenda = document.getElementById('upcoming-events');

  if (!Array.isArray(events)) {
    if (agenda) {
      const contact = element('a', 'email the guild');
      contact.href = 'mailto:lispinning@gmail.com';
      const note = element('p', 'The calendar is currently unavailable. Please ');
      note.append(contact, ' for the next meeting date.');
      agenda.replaceChildren(note);
      document.getElementById('past').hidden = true;
    }
    return;
  }

  function startDate(event) {
    return new Date(event.allDay ? event.start + 'T12:00:00Z' : event.start);
  }

  function when(event) {
    const start = startDate(event);
    const date = fullDate.format(start);
    if (event.allDay) {
      // iCalendar's end date is the first day outside an all-day event.
      const lastDay = new Date(Date.parse(event.end + 'T12:00:00Z') - 86400000);
      if (lastDay > start) return date + ' – ' + shortDate.format(lastDay);
      return date + ' · All day';
    }
    const end = new Date(event.end);
    if (end <= start) return date + ' · ' + hour.format(start);
    if (localDate.format(start) === localDate.format(end)) return date + ' · ' + hour.format(start) + ' – ' + hour.format(end);
    return date + ', ' + hour.format(start) + ' – ' + fullDate.format(end) + ', ' + hour.format(end);
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function eventId(event) {
    return 'event-' + event.uid + '-' + event.start;
  }

  function tile(date) {
    const box = element('div', '', 'date-tile');
    box.setAttribute('aria-hidden', 'true');
    box.append(element('span', shortMonth.format(date)), element('b', day.format(date)));
    return box;
  }

  function displayBanner(event) {
    const details = banner.querySelector('.featured-when');
    const heading = banner.querySelector('h2');
    if (!event) {
      heading.textContent = 'No upcoming events are listed';
      banner.querySelector('.date-tile').hidden = true;
      banner.querySelector('.eyebrow').textContent = 'Guild calendar';
      banner.querySelector('.text-link').href = 'calendar.html';
      details.replaceChildren();
      return;
    }
    banner.querySelector('.date-tile').replaceWith(tile(startDate(event)));
    banner.querySelector('.eyebrow').textContent = 'On the calendar';
    heading.textContent = event.title;
    details.replaceChildren(element('span', when(event)));
    if (event.location) details.append(element('span', event.location));
    banner.querySelector('.text-link').href = 'calendar.html#' + encodeURIComponent(eventId(event));
  }

  function eventRow(event) {
    const row = element('li', '', 'agenda-event');
    row.id = eventId(event);
    const body = element('div', '', 'agenda-info');
    body.append(element('h3', event.title));
    const time = element('time', when(event));
    time.dateTime = event.start;
    body.append(time);
    if (event.location) body.append(element('p', event.location));
    if (event.status === 'cancelled' || event.status === 'tentative') {
      body.append(element('strong', event.status === 'cancelled' ? 'Cancelled' : 'Tentative'));
    }
    if (event.url && /^https?:\/\//i.test(event.url)) {
      const link = element('a', 'Event information');
      link.href = event.url;
      body.append(link);
    }
    row.append(tile(startDate(event)), body);
    return row;
  }

  function eventList(items) {
    const list = element('ul', '', 'agenda-list');
    list.append(...items.map(eventRow));
    return list;
  }

  function enableMonthView() {
    const view = document.getElementById('month-view');
    const monthName = format({month: 'long', year: 'numeric'});
    const month = new Date(localDate.format(new Date()).slice(0, 7) + '-01T12:00:00Z');
    const calendarDays = events.map(event => ({
      event,
      first: event.start.slice(0, 10),
      last: event.allDay
        ? new Date(Date.parse(event.end + 'T12:00:00Z') - 86400000).toISOString().slice(0, 10)
        : localDate.format(Math.max(Date.parse(event.start), Date.parse(event.end) - 1))
    }));

    function draw() {
      const grid = document.getElementById('month-days');
      grid.replaceChildren();
      document.getElementById('month-name').textContent = monthName.format(month);
      const firstWeekday = month.getUTCDay();
      const days = new Date(Date.UTC(month.getUTCFullYear(), month.getUTCMonth() + 1, 0)).getUTCDate();
      const prefix = month.toISOString().slice(0, 7);
      const today = localDate.format(new Date());
      let week;
      for (let slot = 0; slot < Math.ceil((firstWeekday + days) / 7) * 7; slot++) {
        if (slot % 7 === 0) {
          week = element('tr');
          grid.append(week);
        }
        const cell = element('td');
        week.append(cell);
        const number = slot - firstWeekday + 1;
        if (number < 1 || number > days) continue;
        const date = prefix + '-' + String(number).padStart(2, '0');
        cell.append(element('span', String(number)));
        if (date === today) cell.setAttribute('aria-current', 'date');
        for (const {event, first, last} of calendarDays) {
          if (date < first || date > last) continue;
          const link = element('a', event.title);
          link.href = '#' + encodeURIComponent(eventId(event));
          cell.append(link);
        }
      }
    }

    view.hidden = false;
    view.addEventListener('toggle', () => { if (view.open) draw(); });
    for (const [button, step] of [['prev-month', -1], ['next-month', 1]]) {
      document.getElementById(button).addEventListener('click', () => {
        month.setUTCMonth(month.getUTCMonth() + step);
        draw();
      });
    }
  }

  let visibleCount = -1;
  let renderedDay;
  function render() {
    const now = new Date();
    const today = localDate.format(now);
    const upcoming = [], past = [];
    for (const event of events) {
      const active = event.allDay ? event.end > today : Date.parse(event.end) > now || Date.parse(event.start) >= now;
      (active ? upcoming : past).push(event);
    }
    if (upcoming.length === visibleCount && today === renderedDay) return;
    visibleCount = upcoming.length;
    renderedDay = today;
    if (banner) displayBanner(upcoming.find(event => event.status !== 'cancelled'));
    if (!agenda) return;
    const anniversary = new Date(today + 'T00:00:00Z');
    anniversary.setUTCFullYear(anniversary.getUTCFullYear() + 1);
    const cutoff = anniversary.toISOString().slice(0, 10);
    const comingUp = [], later = [];
    for (const event of upcoming) {
      (event.start.slice(0, 10) < cutoff ? comingUp : later).push(event);
    }
    agenda.replaceChildren(comingUp.length ? eventList(comingUp) : element('p', 'No events are listed for the next 12 months.'));
    // Keep individual events reachable from the month grid and bookmarked links.
    document.getElementById('linked-events').replaceChildren(...later.map(eventRow));
    const pastContainer = document.getElementById('past-events');
    pastContainer.replaceChildren();
    const groups = new Map();
    for (const event of past.reverse()) {
      const year = event.start.slice(0, 4);
      if (!groups.has(year)) groups.set(year, []);
      groups.get(year).push(event);
    }
    for (const [year, items] of groups) {
      const group = element('details', '', 'agenda-year');
      group.append(element('summary', year), eventList(items));
      pastContainer.append(group);
    }
    document.getElementById('past').hidden = !past.length;
  }

  render();
  // Advance an open tab when a timed event ends or a new local day begins.
  setInterval(render, 60000);
  if (!agenda) return;
  enableMonthView();
  function revealEvent() {
    if (!location.hash.startsWith('#event-')) return;
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const event = document.getElementById(id);
    if (event) {
      for (let ancestor = event.parentElement; ancestor; ancestor = ancestor.parentElement) {
        if (ancestor instanceof HTMLDetailsElement) ancestor.open = true;
      }
      event.scrollIntoView();
    }
  }
  window.addEventListener('hashchange', revealEvent);
  revealEvent();
})();
