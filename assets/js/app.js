(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const eur = n => n.toLocaleString('de-DE', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }) + ' €';

  // Navigation
  const burger = $('#burger'), menu = $('#menu');
  if (burger && menu) {
    burger.addEventListener('click', () => {
      const open = menu.classList.toggle('open');
      burger.setAttribute('aria-expanded', open);
    });
    menu.addEventListener('click', e => { if (e.target.closest('a')) { menu.classList.remove('open'); burger.setAttribute('aria-expanded', false); } });
  }
  const y = $('#year'); if (y) y.textContent = new Date().getFullYear();

  // Einblend-Animation
  document.documentElement.classList.add('js');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .12 });
    document.querySelectorAll('.reveal').forEach(el => io.observe(el));
  } else document.querySelectorAll('.reveal').forEach(el => el.classList.add('in'));

  // Eingebettete Daten (data/data.js) erlauben das Öffnen per Doppelklick (file://); sonst JSON per fetch
  const loadData = () => window.SITE_DATA ? Promise.resolve([window.SITE_DATA.products, window.SITE_DATA.site])
    : Promise.all([fetch('data/products.json').then(r => r.json()), fetch('data/site.json').then(r => r.json())]);
  const catalog = $('#catalog');
  if (!catalog) return;

  loadData()
    .then(([data, site]) => { renderSite(site); initCatalog(data, site); })
    .catch(() => { catalog.innerHTML = '<p class="empty">Das Sortiment konnte nicht geladen werden. Bitte Seite neu laden oder <a href="AschkeBesaitungsserviceAngebot.pdf">das Angebot als PDF</a> öffnen.</p>'; });

  function renderSite(site) {
    $('#handover').innerHTML = site.handover.map(h => `<article class="card"><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></article>`).join('');
    $('#services').innerHTML = site.services.map(s => `<div class="price-row"><span>${esc(s.title)}<small>${esc(s.note)}</small></span><strong>${esc(s.price)}</strong></div>`).join('');
    $('#priceNote').textContent = site.priceNote;
    $('#kulanzIntro').textContent = site.kulanz.intro;
    $('#kulanzRows').innerHTML = site.kulanz.rows.map(r => `<tr><td>${esc(r.reason)}</td><td>${esc(r.result)}</td></tr>`).join('');
    $('#kulanzGrip').textContent = site.kulanz.grip;
    $('#diademNote').textContent = site.diademNote;
  }

  function initCatalog(data, site) {
    const { categories, products } = data;
    const state = { q: '', cat: 'all', sort: 'name', tagAnd: false, soldout: false, brand: new Set(), tag: new Set(), material: new Set(), shape: new Set(), color: new Set(), diameter: new Set(), thickness: new Set() };
    const materialById = Object.fromEntries(data.materials.map(x => [x.id, x]));
    const shapeById = Object.fromEntries(data.shapes.map(x => [x.id, x]));
    const catById = Object.fromEntries(categories.map(c => [c.id, c]));
    const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

    const brands = [...new Set(products.map(p => p.brand).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'de'));
    $('#updated').textContent = 'Stand der Preise und Bestände: ' + new Date(data.updated).toLocaleDateString('de-DE') + '. Änderungen und Irrtümer vorbehalten.';

    const catChips = $('#catChips');
    catChips.innerHTML = [`<button class="chip" data-cat="all" aria-pressed="true">Alle</button>`]
      .concat(categories.map(c => `<button class="chip" data-cat="${esc(c.id)}" aria-pressed="false">${esc(c.title)}</button>`)).join('');
    const catSelect = $('#catSelect');
    catSelect.innerHTML = '<option value="all">Alle</option>' +
      categories.map(c => `<option value="${esc(c.id)}">${esc(c.title)}</option>`).join('');
    catChips.addEventListener('click', e => {
      const b = e.target.closest('[data-cat]'); if (!b) return;
      state.cat = b.dataset.cat;
      render();
    });
    catSelect.addEventListener('change', e => { state.cat = e.target.value; render(); });

    const tags = [...new Set(products.flatMap(p => p.tags || []))].sort((a, b) => a.localeCompare(b, 'de'));

    $('#search').addEventListener('input', e => { state.q = norm(e.target.value.trim()).replace(/[^a-z0-9.]+/g, ' ').trim(); render(); });
    $('#sort').addEventListener('change', e => { state.sort = e.target.value; render(); });
    const swatchBg = hex => hex.length > 1 ? `linear-gradient(135deg, ${hex[0]} 50%, ${hex[1]} 50%)` : hex[0];
    const colorOpts = new Map();
    products.forEach(p => { if (p.color && !colorOpts.has(p.color)) colorOpts.set(p.color, p.colorHex); });

    // Saitendurchmesser steckt im Namen (z. B. "Head Lynx 1.25"); Hybride nennen zwei Werte
    const stringCats = new Set(['saitenrollen-tennis', 'saitensets', 'saitenrollen-badminton', 'saiten-squash']);
    const diameters = p => stringCats.has(p.category) ? [...new Set([...p.name.matchAll(/(?<![\d.,])(\d[.,]\d{2})(?![\d.,])/g)].map(m => m[1].replace(',', '.')))] : [];
    const diamLabel = v => v.replace('.', ',') + ' mm';
    const diameterValues = [...new Set(products.flatMap(diameters))].sort((a, b) => a - b);

    const thicknessValues = [...new Set(products.map(p => p.thickness).filter(Boolean))].sort((a, b) => parseFloat(a.replace(',', '.')) - parseFloat(b.replace(',', '.')));

    // Mehrfachauswahl: ODER innerhalb eines Filters, UND zwischen verschiedenen Filtern
    const filters = {
      brand: { get: p => [p.brand], values: brands.map(v => ({ value: v, label: v })) },
      tag: { get: p => p.tags || [], values: tags.map(v => ({ value: v, label: v })) },
      material: { get: p => [p.material], values: data.materials.map(v => ({ value: v.id, label: v.title })) },
      color: { get: p => [p.color], values: [...colorOpts.keys()].sort((a, b) => a.localeCompare(b, 'de')).map(v => ({ value: v, label: v, hex: colorOpts.get(v) })) },
      shape: { get: p => [shapeById[p.shape]?.title], values: [...new Set(data.shapes.map(v => v.title))].map(v => ({ value: v, label: v })) },
      diameter: { get: diameters, values: diameterValues.map(v => ({ value: v, label: diamLabel(v) })) },
      thickness: { get: p => [p.thickness], values: thicknessValues.map(v => ({ value: v, label: v })) }
    };
    const filterKeys = Object.keys(filters);
    const closeMenus = except => document.querySelectorAll('.cdd-list').forEach(l => { if (l !== except) { l.hidden = true; l.parentElement.querySelector('.cdd-btn').setAttribute('aria-expanded', 'false'); } });
    filterKeys.forEach(key => {
      const dd = $('#dd-' + key), btn = $('.cdd-btn', dd), list = $('.cdd-list', dd);
      btn.addEventListener('click', () => { const open = list.hidden; closeMenus(list); list.hidden = !open; btn.setAttribute('aria-expanded', String(open)); });
      list.addEventListener('click', e => {
        e.stopPropagation(); // Liste wird neu gerendert; der Dokument-Handler würde das Menü sonst schließen
        const li = e.target.closest('li'); if (!li) return;
        const v = li.dataset.v;
        if (!v) state[key].clear(); else if (!state[key].delete(v)) state[key].add(v);
        render();
      });
    });
    document.addEventListener('click', e => { if (!e.target.closest('.cdd')) closeMenus(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenus(); });
    $('#tagAnd').addEventListener('change', e => { state.tagAnd = e.target.checked; render(); });
    $('#soldout').addEventListener('change', e => { state.soldout = e.target.checked; render(); });

    const stockBadge = p => {
      if (p.stock !== undefined && p.stock <= 0) return '<span class="stock out">Ausverkauft</span>';
      return '<span class="stock ok">Verfügbar</span>';
    };
    // Querschnitt der Saite: Kreis oder regelmäßiges Vieleck
    const shapeSvg = sh => {
      const c = 12, r = 9, f = n => n.toFixed(2);
      let inner;
      if (sh.icon === 'star') {
        const n = sh.sides || 6;
        inner = `<polygon points="${Array.from({ length: 2 * n }, (_, i) => { const a = -Math.PI / 2 + i * Math.PI / n, k = i % 2 ? 4.6 : 10; return f(c + k * Math.cos(a)) + ',' + f(c + k * Math.sin(a)); }).join(' ')}"/>`;
      } else if (sh.icon === 'rough') {
        inner = `<circle cx="${c}" cy="${c}" r="6.6"/>` + Array.from({ length: 14 }, (_, i) => { const a = i * 2.4, d = i % 3 ? 0.65 : 0.9; return `<circle class="dot" cx="${f(c + (6.6 + d * 0.8) * Math.cos(a))}" cy="${f(c + (6.6 + d * 0.8) * Math.sin(a))}" r="${d}"/>`; }).join('');
      } else if (!sh.sides) {
        inner = `<circle cx="${c}" cy="${c}" r="${r}"/>`;
      } else {
        const off = sh.sides === 4 ? Math.PI / 4 : -Math.PI / 2, rr = sh.sides === 4 ? 8.5 : r;
        inner = `<polygon points="${Array.from({ length: sh.sides }, (_, i) => { const a = off + i * 2 * Math.PI / sh.sides; return f(c + rr * Math.cos(a)) + ',' + f(c + rr * Math.sin(a)); }).join(' ')}"/>`;
      }
      return `<svg viewBox="0 0 24 24" aria-hidden="true">${inner}</svg>`;
    };
    const swatch = p => {
      if (!p.colorHex) return '';
      const bg = p.colorHex.length > 1 ? `linear-gradient(135deg, ${p.colorHex[0]} 50%, ${p.colorHex[1]} 50%)` : p.colorHex[0];
      return `<span class="chip-info"><i class="swatch" style="background:${esc(bg)}" aria-hidden="true"></i>${esc(p.color)}</span>`;
    };
    const shortName = p => p.name.toLowerCase().startsWith(p.brand.toLowerCase() + ' ') ? p.name.slice(p.brand.length + 1) : p.name;
    const cardHtml = p => {
      const cat = catById[p.category];
      const meta = [p.colorHex ? '' : p.color, p.weight, p.thickness && 'Griffbandstärke ' + p.thickness].filter(Boolean).join(' · ');
      const sh = p.shape && shapeById[p.shape];
      const props = [swatch(p), p.material ? `<span class="chip-info">${esc(materialById[p.material]?.title || p.material)}</span>` : '',
        sh ? `<span class="chip-info shape" title="Saitenform: ${esc(sh.title)}">${shapeSvg(sh)}${esc(sh.title)}</span>` : ''].join('');
      const priceNote = cat.priceNote ? `<small class="meta">${esc(cat.priceNote)}</small>` : '';
      return `<article class="product${p.stock === 0 ? ' soldout' : ''}" data-cat="${esc(p.category)}">
        <div class="pic">${p.image ? `<img src="${esc(p.image)}" alt="${esc(p.name)}" loading="lazy">` : '<span class="ph" aria-hidden="true">◎</span>'}</div>
        <div class="body">
          <span class="brand-l">${esc(p.brand)}</span>
          <h4>${esc(shortName(p))}</h4>
          ${props ? `<div class="props">${props}</div>` : ''}
          ${p.structureImage ? `<figure class="structure"><img src="${esc(p.structureImage)}" alt="Saitenstruktur ${esc(p.name)}" loading="lazy"><figcaption>Saitenaufbau</figcaption></figure>` : ''}
          ${meta ? `<div class="meta">${esc(meta)}</div>` : ''}
          ${p.tags ? `<div class="tags">${p.tags.map(t => `<span class="tag">${esc(t)}</span>`).join('')}</div>` : ''}
          ${p.comment ? `<div class="meta">${esc(p.comment)}</div>` : ''}
          ${p.deposit ? `<div class="meta">Kaution ${eur(p.deposit)}</div>` : ''}
          <div class="foot"><div><span class="price">${eur(p.price)}</span>${priceNote ? '<br>' + priceNote : ''}</div>${stockBadge(p)}</div>
        </div></article>`;
    };

    $('#resetFilters').addEventListener('click', () => {
      filterKeys.forEach(k => state[k].clear());
      Object.assign(state, { tagAnd: false, soldout: false });
      $('#soldout').checked = false; $('#tagAnd').checked = false;
      render();
    });

    function matchingProducts(except = '') {
      return products.filter(p => {
        if (except !== 'cat' && state.cat !== 'all' && p.category !== state.cat) return false;
        for (const key of filterKeys) {
          const sel = state[key];
          if (key === except || !sel.size) continue;
          const vals = filters[key].get(p);
          if (key === 'tag' && state.tagAnd ? ![...sel].every(v => vals.includes(v)) : !vals.some(v => sel.has(v))) return false;
        }
        if (p.stock === 0 && !state.soldout) return false;
        if (state.q) {
          const hay = ' ' + norm([p.brand, p.name, p.color, p.comment, ...(p.tags || []), catById[p.category].title, p.sub, p.material, p.shape].filter(Boolean).join(' ')).replace(/[^a-z0-9.]+/g, ' ');
          // Treffer nur am Wortanfang (sonst findet "dun" z. B. "Rückmeldung")
          if (!state.q.split(/\s+/).every(w => hay.includes(' ' + w))) return false;
        }
        return true;
      });
    }

    function updateFilterOptions() {
      const swatchHtml = hex => hex ? `<i class="swatch" style="background:${esc(swatchBg(hex))}"></i>` : '';
      filterKeys.forEach(key => {
        const f = filters[key], sel = state[key], dd = $('#dd-' + key), list = $('.cdd-list', dd), btn = $('.cdd-btn', dd);
        const available = new Set(matchingProducts(key).flatMap(f.get).filter(Boolean));
        const values = f.values.filter(v => available.has(v.value) || sel.has(v.value));
        dd.hidden = !values.length;
        const scroll = list.scrollTop;
        list.innerHTML = `<li role="option" data-v="" aria-selected="${!sel.size}"><span>alle</span></li>` + values.map(v =>
          `<li role="option" data-v="${esc(v.value)}" aria-selected="${sel.has(v.value)}"><i class="check" aria-hidden="true"></i>${swatchHtml(v.hex)}<span>${esc(v.label)}</span></li>`).join('');
        list.scrollTop = scroll;
        const chosen = f.values.filter(v => sel.has(v.value));
        btn.innerHTML = chosen.length === 1 ? `${swatchHtml(chosen[0].hex)}<span class="cdd-cur">${esc(chosen[0].label)}</span>`
          : `<span class="cdd-cur">${chosen.length ? chosen.length + ' gewählt' : 'alle'}</span>`;
      });
      $('#tagAndWrap').hidden = state.tag.size < 2 && !state.tagAnd;
      const availableCategories = new Set(matchingProducts('cat').map(p => p.category));
      catChips.querySelectorAll('[data-cat]').forEach(button => {
        button.disabled = button.dataset.cat !== 'all' && button.dataset.cat !== state.cat && !availableCategories.has(button.dataset.cat);
        button.setAttribute('aria-pressed', String(button.dataset.cat === state.cat));
      });
      [...catSelect.options].forEach(option => {
        option.disabled = option.value !== 'all' && option.value !== state.cat && !availableCategories.has(option.value);
      });
      catSelect.value = state.cat;
    }

    function render() {
      const active = filterKeys.reduce((n, k) => n + state[k].size, 0) + (state.soldout ? 1 : 0);
      $('#filterBadge').textContent = active; $('#filterBadge').hidden = !active;
      updateFilterOptions();
      const list = matchingProducts();
      const byName = (a, b) => a.name.localeCompare(b.name, 'de', { numeric: true, sensitivity: 'base' });
      const cmp = { name: byName, 'price-asc': (a, b) => a.price - b.price || byName(a, b), 'price-desc': (a, b) => b.price - a.price || byName(a, b) }[state.sort];
      $('#count').textContent = list.length + (list.length === 1 ? ' Produkt' : ' Produkte');
      if (!list.length) { catalog.innerHTML = '<p class="empty">Nichts gefunden. Probieren Sie einen anderen Suchbegriff – oder fragen Sie mich einfach direkt an.</p>'; return; }
      catalog.innerHTML = categories.map(c => {
        const items = list.filter(p => p.category === c.id).sort(cmp);
        if (!items.length) return '';
        const subs = c.subcategories || [{ id: undefined, title: '' }];
        const groups = subs.map(sc => ({ sc, list: items.filter(p => p.sub === sc.id) })).filter(g => g.list.length);
        return `<section class="cat-block" aria-labelledby="h-${esc(c.id)}"><h3 id="h-${esc(c.id)}">${esc(c.title)}</h3>${c.subtitle ? `<p class="sub">${esc(c.subtitle)}</p>` : ''}${groups.map(g => `${g.sc.title ? `<h4 class="subcat">${esc(g.sc.title)} <span>${g.list.length}</span></h4>` : ''}<div class="products">${g.list.map(cardHtml).join('')}</div>`).join('')}</section>`;
      }).join('');
    }
    render();
  }
})();
