#!/usr/bin/env python3
"""Ottimizza le foto per il web.

Uso: python3 tools/foto.py <cartella-con-le-foto-originali>

Per ogni foto elencata in FOTO crea in assets/photos/ le versioni WebP larghe 640, 1100 e 1800 px
e aggiorna assets/photos/manifest.json (usato da build.py per width/height e srcset).
Gli originali non vanno nel repository: restano nella cartella indicata.
Per aggiungere una foto: aggiungere una riga a FOTO (nome-web: file originale) e rilanciare.
Richiede Pillow (pip install pillow).
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageOps

FOTO = {
    "combinata-laser": "CombinataLaser.jpg",
    "combinata-laser-2": "CombinataLaser2.jpg",
    "combinata-laser-3": "CombinataLaser3.jpg",
    "componenti-inox": "Compo1.jpg",
    "componenti-stampati": "Compo3.jpg",
    "componenti-piegati": "Compo4.jpg",
    "telai-verniciati": "Compo6.jpg",
    "componenti-arredo": "Compo7.jpg",
    "involucri-verniciati": "Compo8.jpg",
    "pannelli-inox": "Compo10.jpg",
    "componenti-quadri": "Compo11.jpg",
    "sede-rolla": "IMG_7805.jpeg",
    "piegatrice": "Piegatrice.jpg",
    "piegatrice-laser": "PiegatriceLaser.jpg",
    "piegatrice-laser-2": "PiegatriceLaser_2.jpg",
    "pretrattamento": "Vasche1.jpg",
    "pretrattamento-2": "Vasche2.jpg",
    "verniciatura-cabina": "Verniciatura1.jpg",
    "verniciatura-pezzi-neri": "Verniciatura2.jpg",
    "verniciatura-linea": "Verniciatura4.jpg",
    "verniciatura-carico": "Verniciatura5.jpg",
    "verniciatura-manuale": "Verniciatura6.jpg",
    "verniciatura-operatore": "Verniciatura8.jpg",
}
WIDTHS = [640, 1100, 1800]

src = Path(sys.argv[1])
out = Path(__file__).resolve().parent.parent / "assets" / "photos"
out.mkdir(parents=True, exist_ok=True)
manifest = {}
for name, fname in FOTO.items():
    f = src / fname
    if not f.exists():
        print("manca:", f); continue
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    ws = []
    for w in WIDTHS:
        if w > im.width: continue
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(out / f"{name}-{w}.webp", "WEBP", quality=76, method=6)
        ws.append(w)
    manifest[name] = {"w": im.width, "h": im.height, "widths": ws, "source": fname}
    print("ok", name)
(out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
