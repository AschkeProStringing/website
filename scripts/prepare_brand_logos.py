#!/usr/bin/env python3
"""Wandelt die Herstellerlogos in einfarbige Masken (Graustufen-PNG, weiß = Logo) um.

Aufruf:  python scripts/prepare_brand_logos.py <ordner_mit_originallogos>
Ergebnis: assets/img/brands/<name>.png (zugeschnitten, max. 700 px breit)
Zusätzlich zu scripts/requirements.txt benötigt: cairosvg und numpy.
"""
import io
import sys
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / "assets/img/brands"
OUT.mkdir(parents=True, exist_ok=True)
INVERT = {"tourna", "yonex"}  # weißes Motiv auf farbigem Feld -> das weiße Motiv als Logo
LETTERING = {"stringlab"}  # dunkler Schriftzug auf gelber Fläche


def load(p):
    if p.suffix == ".svg":
        return Image.open(io.BytesIO(cairosvg.svg2png(url=str(p), output_width=1400))).convert("RGBA")
    return Image.open(p).convert("RGBA")


def mask_of(img, invert, lettering=False):
    a = np.asarray(img).astype(float)
    alpha = a[..., 3]
    rgb = a[..., :3]
    if invert:
        lum = rgb.mean(axis=2)
        return np.clip((lum - 150) * 255 / 60, 0, 255) * (alpha / 255)
    if lettering:
        lum = rgb.mean(axis=2)
        return np.clip((130 - lum) * 255 / 35, 0, 255) * (alpha / 255)
    if (alpha < 250).mean() > 0.05:
        return alpha
    corner = rgb[:4, :4].reshape(-1, 3).mean(axis=0)
    diff = np.abs(rgb - corner).max(axis=2)
    return np.clip((diff - 25) * 255 / 70, 0, 255)


for p in sorted(SRC.iterdir()):
    if p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".svg"}:
        continue
    stem = p.stem.lower()
    name = {"logo-yonex": "yonex", "logo_msv_1000": "msv", "polifibre_logo": "polyfibre", "signumpro": "signum",
            "head_logo.svg": "head", "wilson-logo.svg": "wilson", "luxilon-logo-white": "luxilon",
            "restring_1200x1200": "restring", "diadem_logo_teal_stacked": "diadem",
            "tecnifibre_logo": "tecnifibre", "silvesterlogo": "silvester"}.get(stem, stem)
    m = Image.fromarray(mask_of(load(p), name in INVERT, name in LETTERING).astype("uint8"), "L")
    box = m.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not box:
        print("leer:", p.name)
        continue
    m = m.crop(box)
    if m.width > 700:
        m = m.resize((700, round(m.height * 700 / m.width)), Image.LANCZOS)
    m.save(OUT / f"{name}.png", optimize=True)
    print(name, m.size)
