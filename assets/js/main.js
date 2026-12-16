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
  // Due categorie: statistiche (GA4) e marketing (LinkedIn Insight Tag, Meta Pixel).
  // GTM si carica solo se almeno una categoria e' accettata. La scelta resta valida 6 mesi.
  // In GTM: i tag LinkedIn e Meta devono partire SOLO se la variabile di livello dati
  // consent_marketing = granted; GA4 solo se consent_statistics = granted (vedi README).
  const id = window.ROLLA_GTM;
  const box = document.getElementById('consent');
  if (id && box) {
    const KEY = 'rolla-consent', MAX = 182 * 24 * 3600 * 1000;
    const opts = document.getElementById('consent-opts');
    const cb = (k) => box.querySelector('[data-consent-cat="' + k + '"]');
    const custom = box.querySelector('[data-consent="custom"]');
    let loaded = false;
    const read = () => { try { const v = JSON.parse(localStorage.getItem(KEY)); return v && typeof v.s === 'boolean' && Date.now() - v.t < MAX ? v : null; } catch (e) { return null; } };
    const save = (s, m) => { try { localStorage.setItem(KEY, JSON.stringify({ s, m, t: Date.now() })); } catch (e) {} };
    const g = (on) => (on ? 'granted' : 'denied');
    const load = (c) => {
      if (loaded || !(c.s || c.m)) return; loaded = true;
      gtag('consent', 'update', { analytics_storage: g(c.s), ad_storage: g(c.m), ad_user_data: g(c.m), ad_personalization: g(c.m) });
      dataLayer.push({ event: 'rolla_consent', consent_statistics: g(c.s), consent_marketing: g(c.m) });
      dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
      const s = document.createElement('script'); s.async = true;
      s.src = 'https://www.googletagmanager.com/gtm.js?id=' + encodeURIComponent(id);
      document.head.appendChild(s);
    };
    const show = () => {
      const c = read() || { s: false, m: false };
      cb('stat').checked = c.s; cb('mkt').checked = c.m;
      box.hidden = false;
    };
    const choice = read();
    if (choice) load(choice); else show();
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-consent]'); if (!b) return;
      const v = b.dataset.consent;
      if (v === 'custom') { opts.hidden = !opts.hidden; custom.setAttribute('aria-expanded', String(!opts.hidden)); return; }
      const c = v === 'granted' ? { s: true, m: true } : v === 'denied' ? { s: false, m: false } : { s: cb('stat').checked, m: cb('mkt').checked };
      save(c.s, c.m); box.hidden = true; opts.hidden = true; custom.setAttribute('aria-expanded', 'false');
      if (loaded) location.reload();   // scelta cambiata con GTM gia' attivo: ricarica con i nuovi consensi
      else load(c);
    });
    document.querySelectorAll('[data-consent-open]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); show(); }));
  }
}
