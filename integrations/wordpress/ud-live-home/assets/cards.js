(function () {
  const titles = {
    rotation: 'EN ROTACIÓN',
    vendor: 'VENDEDOR DESTACADO',
    loot: 'BOTÍN OBSERVADO'
  };

  function bungieImage(value) {
    try {
      const url = new URL(value);
      return url.protocol === 'https:' && url.hostname === 'www.bungie.net' ? url.href : '';
    } catch { return ''; }
  }

  function element(doc, tag, className, value) {
    const node = doc.createElement(tag);
    if (className) node.className = className;
    if (value) node.textContent = value;
    return node;
  }

  function dateLabel(value) {
    const instant = new Date(value);
    if (Number.isNaN(instant.getTime())) return 'Hora no disponible';
    return new Intl.DateTimeFormat('es-ES', {
      timeZone: 'Europe/Madrid', day: 'numeric', month: 'short',
      hour: '2-digit', minute: '2-digit'
    }).format(instant);
  }

  function renderCards(root, payload, doc = document) {
    const cards = payload?.cards ?? {};
    const grid = element(doc, 'div', 'ud-live-grid');
    for (const kind of ['rotation', 'vendor', 'loot']) {
      const card = cards[kind] ?? { status: 'unavailable' };
      const article = element(doc, 'article', `ud-live-card ud-live-card-${kind}`);
      article.append(element(doc, 'p', 'ud-live-eyebrow', titles[kind]));
      if (card.status === 'unavailable') {
        article.append(element(doc, 'p', 'ud-live-empty', 'Datos temporalmente no disponibles'));
      } else {
        const imageUrl = bungieImage(card.image);
        if (imageUrl) {
          const image = element(doc, 'img', 'ud-live-art');
          image.setAttribute('src', imageUrl);
          image.setAttribute('alt', card.title || '');
          image.setAttribute('loading', 'lazy');
          article.append(image);
        }
        article.append(element(doc, 'h3', 'ud-live-title', card.title || 'Sin nombre'));
        if (card.subtitle) article.append(element(doc, 'p', 'ud-live-subtitle', card.subtitle));
        if (kind === 'vendor' && card.location) {
          article.append(element(doc, 'p', 'ud-live-location', card.location));
        }
        if (kind === 'vendor') {
          const count = Number.isInteger(card.sale_count) && card.sale_count >= 0
            ? `${card.sale_count} ofertas` : '';
          const source = card.origin === 'account' ? 'Cuenta vinculada'
            : card.origin === 'mixed' ? 'Fuente pública y cuenta vinculada'
            : card.origin === 'public' ? 'Fuente pública' : '';
          const meta = [count, source].filter(Boolean).join(' · ');
          if (meta) article.append(element(doc, 'p', 'ud-live-meta', meta));
        }
        if (Array.isArray(card.items) && card.items.length) {
          const items = element(doc, 'div', 'ud-live-items');
          for (const item of card.items.slice(0, 3)) {
            const iconUrl = bungieImage(item.icon);
            if (!iconUrl) continue;
            const icon = element(doc, 'img', 'ud-live-item');
            icon.setAttribute('src', iconUrl);
            icon.setAttribute('alt', item.name || '');
            icon.setAttribute('title', item.name || '');
            items.append(icon);
          }
          article.append(items);
        }
        if (kind === 'loot' && Array.isArray(card.costs) && card.costs.length) {
          const cost = card.costs[0];
          article.append(element(doc, 'p', 'ud-live-cost', `${cost.quantity} ${cost.name}`));
        }
        const status = card.status === 'stale' || payload.state === 'stale'
          ? 'Último dato observado' : 'Última observación';
        article.append(element(doc, 'p', 'ud-live-status', `${status} · ${dateLabel(card.observed_at)}`));
      }
      grid.append(article);
    }
    root.replaceChildren(grid);
  }

  if (typeof document !== 'undefined') {
    for (const root of document.querySelectorAll('.ud-live-home')) {
      let lastPayload = null;
      async function refresh() {
        if (document.visibilityState === 'hidden') return;
        try {
          const response = await fetch(root.dataset.endpoint, { credentials: 'same-origin', cache: 'no-store' });
          if (!response.ok) throw new Error('cards unavailable');
          lastPayload = await response.json();
          renderCards(root, lastPayload);
        } catch {
          if (lastPayload) {
            renderCards(root, { ...lastPayload, state: 'stale' });
          } else {
            renderCards(root, { state: 'unavailable', cards: {} });
          }
        }
      }
      refresh();
      setInterval(refresh, 120000);
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') refresh();
      });
    }
  }

  if (typeof module !== 'undefined') module.exports = { renderCards };
})();
