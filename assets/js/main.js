{
  // menu mobile
  const btn = document.querySelector('.menu-btn');
  const menu = document.getElementById('menu');
  if (btn && menu) {
    btn.addEventListener('click', () => {
      const open = menu.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // modulo richiesta offerta
  // DA CONFIGURARE: impostare data-endpoint sul <form> (es. Formspree, Netlify Forms, script PHP sul server).
  // Senza endpoint, il modulo prepara una e-mail con il programma di posta del visitatore.
  const form = document.querySelector('form.quote');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const msg = form.querySelector('.form-msg');
      const data = new FormData(form);
      const endpoint = form.dataset.endpoint;
      if (endpoint) {
        try {
          const r = await fetch(endpoint, { method: 'POST', body: data, headers: { Accept: 'application/json' } });
          if (!r.ok) throw new Error(r.status);
          form.reset();
          msg.textContent = form.dataset.ok;
        } catch (err) {
          msg.textContent = form.dataset.err;
        }
        return;
      }
      const lines = [];
      for (const [k, v] of data.entries()) {
        if (typeof v === 'string' && v && k !== 'privacy') lines.push(k + ': ' + v);
      }
      const subject = encodeURIComponent(form.dataset.subject || 'Richiesta');
      const body = encodeURIComponent(lines.join('\n'));
      msg.textContent = form.dataset.mail;
      location.href = 'mailto:info@rolla.it?subject=' + subject + '&body=' + body;
    });
  }
}

{
  // Consenso cookie e Google Tag Manager (attivo solo se in src/site.json "gtm" contiene un ID).
  // GTM si carica SOLO dopo "Accetto". La scelta resta valida 6 mesi.
  const id = window.ROLLA_GTM;
  const box = document.getElementById('consent');
  if (id && box) {
    const KEY = 'rolla-consent', MAX = 182 * 24 * 3600 * 1000;
    let loaded = false;
    const read = () => { try { const v = JSON.parse(localStorage.getItem(KEY)); return v && Date.now() - v.t < MAX ? v.c : null; } catch (e) { return null; } };
    const save = (c) => { try { localStorage.setItem(KEY, JSON.stringify({ c, t: Date.now() })); } catch (e) {} };
    const load = () => {
      if (loaded) return; loaded = true;
      gtag('consent', 'update', { analytics_storage: 'granted' });
      dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
      const s = document.createElement('script'); s.async = true;
      s.src = 'https://www.googletagmanager.com/gtm.js?id=' + encodeURIComponent(id);
      document.head.appendChild(s);
    };
    const choice = read();
    if (choice === 'granted') load(); else if (choice === null) box.hidden = false;
    box.addEventListener('click', (e) => {
      const c = e.target.closest('[data-consent]'); if (!c) return;
      const v = c.dataset.consent; const was = read();
      save(v); box.hidden = true;
      if (v === 'granted') load();
      else if (was === 'granted' || loaded) location.reload();   // revoca: ricarica senza GTM
    });
    document.querySelectorAll('[data-consent-open]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); box.hidden = false; }));
  }
}
