'use strict';

// Nur die freigegebene Lesefassung. Namen und Suchbegriffe bleiben im geöffneten Tab.
(() => {
  const [names, facts, lines, sources] = JSON.parse(document.getElementById('lesefassung').textContent);
  const main = document.querySelector('main');
  const current = document.querySelector('#familie');
  const total = names.length;
  const relations = names.map(() => []);
  const events = names.map(() => []);
  const references = sources.map(() => new Set());
  let query = '';

  for (const edge of lines) {
    const [a, b, , ids] = edge;
    relations[a].push(edge);
    relations[b].push(edge);
    for (const id of ids) {
      references[id - 1].add(a);
      references[id - 1].add(b);
    }
  }
  for (const fact of facts) {
    events[fact[0]].push(fact);
    for (const id of fact[4]) references[id - 1].add(fact[0]);
  }

  function el(tag, text = '', cls = '') {
    const item = document.createElement(tag);
    if (text) item.textContent = text;
    if (cls) item.className = cls;
    return item;
  }
  function link(route, label, cls = '') {
    const a = el('a', label, cls);
    a.href = '#' + route;
    return a;
  }
  function person(n, cls = '') {
    return link('person-' + (n + 1), names[n], cls);
  }
  function counter(n, one, many) {
    return n + ' ' + (n === 1 ? one : many);
  }
  function heading(title, kicker) {
    main.append(el('p', kicker, 'kicker'), el('h1', title));
  }
  function evidence(ids) {
    const box = el('div', '', 'refs');
    for (const id of ids) box.append(link('beleg-' + id, 'Beleg ' + id));
    return box;
  }
  function eventCard([n, type, when, text, ids], withName) {
    const card = el('article', '', 'event');
    const top = el('div', '', 'event-head');
    top.append(el('h3', type));
    if (when) top.append(el('strong', when));
    card.append(top);
    if (withName) card.append(person(n));
    card.append(el('p', text), evidence(ids));
    return card;
  }
  function relationCard([a, b, role, ids], focus) {
    const item = el('article', '', 'relation');
    const related = a === focus ? b : a;
    item.append(person(related, 'name'));
    // Die Rollen werden beim Perspektivwechsel nicht umgedeutet.
    item.append(el('p', 'Für ' + names[a] + ' ist ' + names[b] + ' als „' + role + '“ verzeichnet.'));
    item.append(evidence(ids));
    return item;
  }
  function showPerson(n) {
    current.href = '#person-' + (n + 1);
    heading(names[n], 'Familienbuch · Person ' + (n + 1) + ' von ' + total);
    const jumps = el('div', '', 'jumps');
    if (n !== 0) jumps.append(link('person-1', 'Erste Person'));
    if (total > 1) jumps.append(link('weg-' + (n + 1), 'Verbindung suchen'));
    if (jumps.children.length) main.append(jumps);
    const parents = relations[n].filter(edge => edge[4] && edge[0] === n);
    if (parents.length) {
      const area = el('div', '', 'tree');
      const list = el('div', '', 'parents');
      for (const [, p, role, ids] of parents) {
        const node = el('div', '', 'parent');
        node.append(person(p, 'name'), el('small', role), evidence(ids));
        list.append(node);
      }
      area.append(list, el('strong', names[n], 'root'));
      main.append(el('h2', 'Eltern laut Quellen'), area);
    }
    const others = relations[n].filter(edge => !edge[4] || edge[0] !== n);
    if (others.length) {
      main.append(el('h2', parents.length ? 'Weitere Verbindungen' : 'Verbindungen'));
      for (const edge of others) main.append(relationCard(edge, n));
    }
    if (events[n].length) {
      main.append(el('h2', 'Ereignisse und Angaben'));
      for (const fact of events[n]) main.append(eventCard(fact, false));
    }
    main.append(link('personen', 'Alle Personen', 'pill'));
  }

  function norm(s) {
    return s.normalize('NFKD').replace(/\p{M}/gu, '').toLocaleLowerCase('de').replace(/ß/g, 'ss').trim();
  }
  function picker(from = null) {
    const input = el('input');
    input.type = 'search';
    input.id = 'suchfeld';
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.placeholder = 'Name oder Teil des Namens';
    input.value = from === null ? query : '';
    const label = el('label', from === null ? 'Person suchen' : 'Zielperson suchen');
    label.htmlFor = input.id;
    const count = el('p', '', 'minor');
    count.setAttribute('role', 'status');
    const list = el('div', '', 'list');
    const more = el('button', 'Weitere anzeigen', 'pill');
    const all = names.map((value, i) => [norm(value), i]).filter(([, i]) => i !== from);
    all.sort((a, b) => a[0].localeCompare(b[0], 'de'));
    let matches;
    let offset;
    function next() {
      const first = offset;
      for (const [, i] of matches.slice(offset, offset + 40)) {
        const row = from === null ? person(i) : link('weg-' + (from + 1) + '-' + (i + 1), names[i]);
        const note = events[i].map(f => f[1] + (f[2] ? ' · ' + f[2] : ''))[0] || '';
        row.append(el('small', 'Person ' + (i + 1) + (note ? ' · ' + note : '')));
        list.append(row);
        offset++;
      }
      more.hidden = offset >= matches.length;
      if (first) list.children[first].focus();
    }
    function filter() {
      if (from === null) query = input.value;
      const terms = norm(input.value).split(/\s+/);
      matches = all.filter(([name]) => terms.every(word => name.includes(word)));
      offset = 0;
      list.replaceChildren();
      count.textContent = matches.length ? counter(matches.length, 'Treffer', 'Treffer')
        : 'Keine Treffer. Versuche eine kürzere Schreibweise.';
      next();
    }
    input.addEventListener('input', filter);
    more.addEventListener('click', next);
    main.append(label, input, count, list, more);
    filter();
  }
  function path(start, end) {
    const queue = [start];
    const previous = new Map([[start, null]]);
    for (let i = 0; i < queue.length && !previous.has(end); i++) {
      const p = queue[i];
      for (const line of relations[p]) {
        const other = p === line[0] ? line[1] : line[0];
        if (!previous.has(other)) {
          previous.set(other, [p, line]);
          queue.push(other);
        }
      }
    }
    const steps = [];
    if (!previous.has(end)) return steps;
    for (let p = end; p !== start;) {
      const [prev, edge] = previous.get(p);
      steps.push([edge, prev]);
      p = prev;
    }
    return steps.reverse();
  }
  function showPath(start, end) {
    current.href = '#person-' + (start + 1);
    heading(end === null ? 'Von ' + names[start] : names[start] + ' und ' + names[end], 'Verbindung suchen');
    if (end === null) {
      main.append(el('p', 'Wähle die zweite Person. Es zählen alle hier belegten Verbindungen, auch Ehe und andere Elternrollen.'));
      picker(start);
    } else {
      const steps = path(start, end);
      if (steps.length) {
        main.append(el('p', 'Dieser Weg hat in der Auswahl die wenigsten Schritte. Die Rollen stehen bei den Belegen.'));
        for (const [i, [edge, from]] of steps.entries()) {
          main.append(el('h2', 'Schritt ' + (i + 1)), relationCard(edge, from));
        }
      } else {
        main.append(el('p', 'Diese Auswahl enthält keinen Weg zwischen beiden Personen. Eine Verwandtschaft bleibt damit offen.'));
      }
      main.append(link('weg-' + (start + 1), 'Anderes Ziel', 'pill'));
    }
    main.append(link('person-' + (start + 1), 'Zurück zu ' + names[start], 'pill'));
  }
  function source(n) {
    heading('Beleg ' + (n + 1), 'Fundstelle');
    main.append(el('p', sources[n], 'quote'), el('h2', 'Personen zu diesem Beleg'));
    const list = el('div', '', 'list');
    for (const p of references[n]) list.append(person(p));
    main.append(list, link('belege', 'Alle Belege', 'pill'));
  }
  function help() {
    heading('Auf dem Handy lesen', 'App & Hilfe');
    main.append(el('h2', 'Eine Person auswählen'),
      el('p', '„Personen“ öffnet die Suche. Tippe auf einen Namen, um die Person in die Mitte zu holen. „Verbindung suchen“ zeigt den Weg zu einer zweiten Person. „Familie“ bringt dich zur zuletzt angesehenen Person.'),
      el('h2', 'Was belegt ist'),
      el('p', 'Die Ansicht enthält nur eine Auswahl. Eine fehlende Verbindung kann an der Freigabe liegen. „Belege“ führt zu den Fundstellen. Die Nummern gelten in dieser Ausgabe.'),
      el('h2', 'Auf Android installieren'));
    if (location.protocol === 'file:') {
      main.append(el('p', 'Du liest eine lokale Datei. Für die Installation brauchst du die geschützte HTTPS-Adresse der App. Die Datei enthält persönliche Angaben im Klartext. Gib sie nur an berechtigte Personen weiter.'));
    } else if (matchMedia('(display-mode: standalone)').matches) {
      main.append(el('p', 'Die App läuft im eigenen Fenster. Lass die Internetverbindung aktiv und öffne die App bei Änderungen neu.'));
    } else {
      main.append(el('p', 'Öffne diese Adresse in Chrome und melde dich bei Bedarf an. Tippe auf ⋮, dann auf „Installieren und Verknüpfung erstellen“ oder „Zum Startbildschirm hinzufügen“ und auf „Installieren“. Fehlt die Auswahl, kannst du im Browser weiterlesen.'));
    }
    main.append(el('p', 'Es gibt keinen eigenen Offline-Speicher. Eine Installation ersetzt weder die Anmeldung noch eine Sicherung. Auf einem fremden Gerät bitte keine Kopie ablegen.'),
      link('person-1', 'Erste Person öffnen', 'pill'));
  }
  function render(moveFocus = true) {
    const hash = location.hash.slice(1);
    if (hash === 'inhalt' && main.querySelector('h1')) {
      main.focus();
      return;
    }
    const route = /^(person|beleg|weg)-([1-9]\d*)(?:-([1-9]\d*))?$/.exec(hash);
    const pos = route ? Number(route[2]) - 1 : -1;
    const dest = route?.[3] ? Number(route[3]) - 1 : null;
    main.replaceChildren();
    let section = 'familie';
    if (hash === 'personen') {
      section = hash;
      heading('Personen', counter(total, 'Person im Familienbuch', 'Personen im Familienbuch'));
      picker();
    } else if (hash === 'ereignisse') {
      section = hash;
      heading('Ereignisse', 'Angaben mit Fundstellen');
      if (!facts.length) main.append(el('p', 'In dieser Auswahl stehen nur Beziehungen.'));
      for (const fact of facts) main.append(eventCard(fact, true));
    } else if (hash === 'belege') {
      section = hash;
      heading('Belege', counter(sources.length, 'Fundstelle', 'Fundstellen'));
      const list = el('div', '', 'list');
      for (const [i, text] of sources.entries()) {
        const a = link('beleg-' + (i + 1), 'Beleg ' + (i + 1));
        a.append(el('small', text));
        list.append(a);
      }
      main.append(list);
    } else if (hash === 'hilfe') {
      section = hash;
      help();
    } else if (route && route[1] === 'beleg' && pos < sources.length && dest === null) {
      section = 'belege';
      source(pos);
    } else if (route && route[1] === 'weg' && pos < total && (dest === null || dest < total) && dest !== pos) {
      showPath(pos, dest);
    } else if (route && route[1] === 'person' && pos < total && dest === null) {
      showPerson(pos);
    } else if (!hash || hash === 'inhalt') {
      showPerson(0);
    } else {
      heading('Ziel nicht gefunden', 'Familienbuch');
      main.append(el('p', 'Die Auswahl hat sich eventuell geändert.'), link('personen', 'Personen durchsuchen', 'pill'));
    }
    for (const a of document.querySelectorAll('nav a,.help')) {
      if ((a.id || a.hash.slice(1)) === section) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    }
    if (moveFocus) {
      main.focus({preventScroll:true});
      window.scrollTo(0, 0);
    }
  }
  if (location.protocol === 'https:' || location.protocol === 'http:') {
    const manifest = el('link');
    manifest.rel = 'manifest';
    manifest.crossOrigin = 'use-credentials';
    manifest.href = './app.webmanifest';
    document.head.append(manifest);
  }
  for (const a of document.querySelectorAll('nav a, header a')) {
    a.addEventListener('click', () => {
      if (a.hash === location.hash) render();
    });
  }
  window.addEventListener('hashchange', () => render());
  render(false);
})();
