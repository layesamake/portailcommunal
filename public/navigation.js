(() => {
  const navigation = document.querySelector('#primary-navigation');
  if (!navigation) return;

  fetch('/publications/navigation/', { credentials: 'omit', headers: { Accept: 'application/json' } })
    .then((response) => {
      if (!response.ok) throw new Error('Menu indisponible');
      return response.json();
    })
    .then((data) => {
      if (!data.configured || !Array.isArray(data.items)) return;
      const links = document.createDocumentFragment();
      for (const item of data.items) {
        if (typeof item.label !== 'string' || typeof item.path !== 'string') continue;
        if (!item.path.startsWith('/') || item.path.startsWith('//') || item.path.includes('\\')) continue;
        let url;
        try {
          url = new URL(item.path, window.location.origin);
        } catch {
          continue;
        }
        if (url.origin !== window.location.origin) continue;
        const link = document.createElement('a');
        link.href = url.pathname + url.search + url.hash;
        link.textContent = item.label;
        if (item.prominent) link.className = 'nav-action';
        if ((url.pathname === '/' && window.location.pathname === '/') ||
            (url.pathname !== '/' && window.location.pathname.startsWith(url.pathname))) {
          link.setAttribute('aria-current', 'page');
        }
        links.append(link);
      }
      navigation.replaceChildren(links);
      navigation.addEventListener('click', (event) => {
        if (!(event.target instanceof Element) || !event.target.closest('a')) return;
        document.querySelector('.site-header')?.classList.remove('menu-open');
        document.querySelector('.menu-button')?.setAttribute('aria-expanded', 'false');
      });
    })
    .catch(() => {});
})();
