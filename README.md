# Sito Rolla, versione 1

Sito statico in tre lingue (IT, EN, DE), senza CMS e senza dipendenze. Serve solo Python 3.

## Come si modifica

| Cosa | Dove |
|---|---|
| Testi di una pagina | `src/pages/<lingua>/<pagina>.html` |
| Title e meta description | Le prime righe di ogni pagina, tra i due `---` |
| Indirizzo, telefono, P.IVA, menu, URL delle pagine, redirect | `src/site.json` |
| Colori, caratteri, impaginazione | `assets/css/style.css` |
| Immagini | `assets/img/` |

Dopo ogni modifica:

```
python3 build.py            # crea dist/, la versione da pubblicare
python3 build.py --preview  # crea preview/, apribile in locale anche senza server
```

Nei testi:
- `{{link:contact}}` diventa il link alla pagina Contatti nella stessa lingua (chiavi in `src/site.json` > `slugs`).
- `<details class="faq"><summary>Domanda</summary><div><p>Risposta</p></div></details>` crea una FAQ e anche i dati strutturati FAQPage per Google e per le AI.
- `{{cta}}` inserisce il blocco finale "Invia un disegno".
- Le righe `<p class="note">` sono promemoria da completare: vanno tolte prima della pubblicazione.

## Cosa genera il build

- 13 pagine per lingua, con `hreflang`, `canonical`, Open Graph e dati strutturati schema.org (Organization, WebPage, BreadcrumbList, Service, FAQPage).
- `sitemap.xml` con le alternative linguistiche.
- `robots.txt` aperto ai motori di ricerca e ai crawler delle AI (GPTBot, ClaudeBot, PerplexityBot, Google-Extended...).
- `llms.txt` e `llms-full.txt`: sintesi e testo completo del sito per gli assistenti AI.
- `_redirects` (Netlify, Cloudflare Pages) e `.htaccess` (Apache): redirect 301 dai vecchi URL WordPress, per non perdere il posizionamento.
- Caratteri ospitati in locale (nessuna chiamata a Google Fonts, nessun cookie).

## Da completare prima della pubblicazione

- Modulo contatti: invia a `assets/php/invia.php`, che inoltra la richiesta a info@rolla.it con il disegno allegato. Verificare con l'hosting che PHP `mail()` sia attivo e che il mittente sito@rolla.it sia autorizzato.
- Informativa privacy completa.
- PDF del company profile in `assets/docs/`.
- Certificazioni, se presenti.

## Pubblicazione sull'hosting attuale

1. `python3 build.py`
2. Caricare il contenuto di `dist/` (compreso il file nascosto `.htaccess`) nella cartella principale del sito, al posto di WordPress.
3. Prima di sostituire WordPress, fare un backup completo del sito attuale e del database.

## Google Search Console, Bing e Google Tag Manager

- Consigliato: proprietà "Dominio" in Search Console verificata con record TXT nel DNS di rolla.it (vale per tutto il dominio e non dipende dal sito).
- In alternativa: incollare il codice del meta tag in `src/site.json` > `verification` > `google` (e `bing` per Bing Webmaster Tools), poi `python3 build.py`.
- Dopo la messa online: inviare `https://www.rolla.it/sitemap.xml` in Search Console e in Bing Webmaster Tools.

## Foto

- Nelle pagine: `{{photo:nome|classe}}` (classi: hero, wide, half, third, quarter). Il testo alternativo nelle tre lingue è in `src/photos.json`.
- Nuova foto: aggiungerla in `tools/foto.py` (FOTO), lanciare `python3 tools/foto.py <cartella-originali>` (crea WebP 640/1100/1800 px in `assets/photos/`), aggiungere l'alt in `src/photos.json`.
- Gli originali ad alta risoluzione non stanno nel repository.
- Google Tag Manager: inserire l'ID (es. `GTM-ABC1234`) in `src/site.json` > `gtm`, poi `python3 build.py`. Il build aggiunge da solo:
  - Consent Mode v2 con tutto negato di default;
  - il banner cookie in tre lingue (Accetto / Rifiuto) e il link "Preferenze cookie" nel footer;
  - la sezione cookie dell'informativa privacy nella versione con Google Analytics (`src/partials/cookies-on-*.html`).
  GTM viene caricato **solo dopo il consenso**. Con `gtm` vuoto il sito resta senza cookie e senza banner.
- In GTM pubblicare solo tag statistici (GA4). Per tag pubblicitari (Google Ads, LinkedIn, Meta) va aggiornata l'informativa e il banner deve offrire scelte separate.
