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
