#!/usr/bin/env python3
"""Erzeugt die ausfüllbaren Gutschein-Vorlagen 5 und 10–12.

Aufruf:  python scripts/build_gutschein.py [ausgabeordner]
Benötigt: pip install -r scripts/requirements.txt
Die Felder (Name, Wert, Datum, Gültigkeit …) sind im PDF ausfüllbar; die Unterschrift bleibt frei.
"""
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Paragraph
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from PIL import Image, ImageChops
from reportlab.lib.utils import ImageReader
from svglib.svglib import svg2rlg

ROOT = Path(__file__).resolve().parent.parent
OUTDIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "gutschein"
OUTDIR.mkdir(parents=True, exist_ok=True)
pdfmetrics.registerFont(TTFont("Sansation", str(ROOT / "assets/fonts/Sansation.ttf")))
site = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))

NAVY = colors.HexColor("#151a30")
NAVY0 = colors.HexColor("#0f1325")
NAVY2 = colors.HexColor("#1f2646")
LINE = colors.HexColor("#323b68")
ORANGE = colors.HexColor("#f59b42")
SILVER = colors.HexColor("#adb0c1")
LIGHT = colors.HexColor("#eef0f8")
PAPER = colors.HexColor("#fbf8f3")
INK = colors.HexColor("#151a30")
GREY = colors.HexColor("#5b6079")

LOGO = ROOT / "assets/img/site/logo.svg"
ICON = ROOT / "assets/img/site/icon.svg"

CONDITIONS = [
    "<b>Geltungsbereich:</b> Der Gutschein gilt für alle Leistungen des Aschke Besaitungsservice "
    "(z. B. Besaitung, Griffbandmontage, Schlägertuning, Schlägervermessung).",
    "<b>Einlösung:</b> Nur gegen Vorlage des Original-Gutscheins nach vorheriger Terminabsprache. "
    "Eine Barauszahlung ist ausgeschlossen. Bei Wertgutscheinen bleibt ein Restbetrag erhalten, "
    "ein Mehrbetrag ist selbst zu zahlen.",
    "<b>Befristet:</b> Der Gutschein ist bis zum angegebenen Datum einlösbar. Wird er bis dahin nicht eingelöst, "
    "erstattet der Aussteller den Gutscheinwert an die schenkende Person.",
    "<b>Unbefristet:</b> Der Gutschein hat kein Ablaufdatum. Die gesetzliche Verjährung bleibt unberührt.",
    "Bei Verlust oder Diebstahl wird kein Ersatz geleistet.",
]


def draw_svg(c, path, x, y, width):
    d = svg2rlg(str(path))
    k = width / d.width
    d.scale(k, k)
    renderPDF.draw(d, c, x, y)
    return d.height * k


BRAND_DIR = ROOT / "assets/img/brands"
_brand_shapes = {}


def brand_logos(c, x0, y0, x1, y1, color, alpha=0.06, cell=(34 * mm, 19 * mm), angle=-10,
                background=NAVY0):
    """Zeichnet die Herstellerlogos als dezente, druckfreundliche Vektorformen."""
    files = sorted(BRAND_DIR.glob("*.png"))
    if not files:
        raise FileNotFoundError(f"Keine Herstellerlogos in {BRAND_DIR}")
    tinted = []
    for f in files:
        if f not in _brand_shapes:
            mask = Image.open(f).convert("L")
            width = min(mask.width, 280)
            height = max(1, round(mask.height * width / mask.width))
            mask = mask.resize((width, height), Image.Resampling.LANCZOS).point(
                lambda value: 255 if value >= 128 else 0)
            pixels = mask.load()
            active = {}
            rectangles = []
            for row in range(height):
                runs = []
                start = None
                for col in range(width):
                    if pixels[col, row] and start is None:
                        start = col
                    elif not pixels[col, row] and start is not None:
                        runs.append((start, col))
                        start = None
                if start is not None:
                    runs.append((start, width))
                run_set = set(runs)
                for run, top in active.items():
                    if run not in run_set:
                        rectangles.append((run[0], top, run[1], row))
                active = {run: active.get(run, row) for run in runs}
            rectangles.extend((run[0], top, run[1], height) for run, top in active.items())
            _brand_shapes[f] = (width, height, rectangles)
        mask_width, mask_height, rectangles = _brand_shapes[f]
        tinted.append((mask_width, mask_height, rectangles, mask_width / mask_height))
    fill = colors.Color(
        color.red * alpha + background.red * (1 - alpha),
        color.green * alpha + background.green * (1 - alpha),
        color.blue * alpha + background.blue * (1 - alpha),
    )
    c.saveState()
    p = c.beginPath()
    p.rect(x0, y0, x1 - x0, y1 - y0)
    c.clipPath(p, stroke=0, fill=0)
    c.translate((x0 + x1) / 2, (y0 + y1) / 2)
    c.rotate(angle)
    span = max(x1 - x0, y1 - y0) * 1.3
    cw, ch = cell
    n, r, y = len(tinted), 0, -span / 2
    while y < span / 2:
        x, k = -span / 2 - (r % 2) * cw / 2, r * 7
        while x < span / 2:
            mask_width, mask_height, rectangles, ratio = tinted[k % n]
            w = min(cw * 0.78, ch * 0.78 * ratio)
            hh = w / ratio
            left = x + (cw - w) / 2
            bottom = y + (ch - hh) / 2
            path = c.beginPath()
            for x0, y0, x1, y1 in rectangles:
                path.rect(left + x0 * w / mask_width, bottom + (mask_height - y1) * hh / mask_height,
                          (x1 - x0) * w / mask_width, (y1 - y0) * hh / mask_height)
            c.setFillColor(fill)
            c.drawPath(path, stroke=0, fill=1)
            x += cw
            k += 1
        y += ch
        r += 1
    c.restoreState()


_ersa = {}


def ersa_badge(c, x, y, width=38 * mm, fill=colors.white, opacity=0.85):
    """ERSA-Logo (Professional Stringer) auf heller Plakette; (x, y) ist die linke untere Ecke."""
    if "img" not in _ersa:
        src = Image.open(ROOT / "assets/img/site/ersa.jpg").convert("RGB")
        # Weißen Hintergrund in Transparenz umrechnen, damit die Plakette durchscheint.
        r, g, b = ImageChops.invert(src).split()
        alpha = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 0 if v < 8 else v)
        rgba = Image.new("RGBA", src.size)
        out, pixels, apx = rgba.load(), src.load(), alpha.load()
        for yy in range(src.height):
            for xx in range(src.width):
                al = apx[xx, yy]
                out[xx, yy] = (0, 0, 0, 0) if not al else tuple(
                    max(0, round(255 - (255 - v) * 255 / al)) for v in pixels[xx, yy]) + (al,)
        _ersa["img"] = ImageReader(rgba)
    pad = 2.2 * mm
    iw = width - 2 * pad
    ih = iw * 597 / 1000
    c.saveState()
    c.setFillAlpha(opacity)
    c.setFillColor(fill)
    c.roundRect(x, y, width, ih + 2 * pad, 2 * mm, stroke=0, fill=1)
    c.drawImage(_ersa["img"], x + pad, y + pad, iw, ih, mask="auto")
    c.restoreState()
    return ih + 2 * pad


def qr_links(c, first, second):
    """Zwei lesbare QR-Codes mit weißem Rand und Beschriftung."""
    for (left, y), url, caption in [
        (first, site["website"] + "AschkeBesaitungsserviceAngebot.pdf", "ANGEBOTS-PDF"),
        (second, site["website"] + "#produkte", "PRODUKTE"),
    ]:
        size = 23 * mm
        c.setFillColor(colors.white)
        c.roundRect(left, y, size, 28 * mm, 1.5 * mm, stroke=0, fill=1)
        widget = QrCodeWidget(url)
        bounds = widget.getBounds()
        scale = (21 * mm) / (bounds[2] - bounds[0])
        drawing = Drawing(21 * mm, 21 * mm,
                          transform=[scale, 0, 0, scale, -bounds[0] * scale, -bounds[1] * scale])
        drawing.add(widget)
        renderPDF.draw(drawing, c, left + mm, y + 6 * mm)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 6)
        c.drawCentredString(left + size / 2, y + 2.4 * mm, caption)
        c.linkURL(url, (left, y, left + size, y + 28 * mm), relative=0)


def para(c, text, x, y_top, width, size=7.6, color=INK, leading=None, font="Helvetica"):
    """Zeichnet einen Absatz mit Oberkante y_top, gibt die Höhe zurück."""
    st = ParagraphStyle("p", fontName=font, fontSize=size, leading=leading or size * 1.38, textColor=color)
    p = Paragraph(text, st)
    _, h = p.wrap(width, 1000)
    p.drawOn(c, x, y_top - h)
    return h


def conditions(c, x, y_top, width, color, head_color, size=7.4):
    c.setFillColor(head_color)
    c.setFont("Sansation", 9)
    c.drawString(x, y_top - 9, "Bedingungen")
    y = y_top - 15
    for i, t in enumerate(CONDITIONS, 1):
        c.setFillColor(head_color)
        c.setFont("Helvetica-Bold", size)
        c.drawString(x, y - size, f"{i}.")
        h = para(c, t, x + 4.5 * mm, y, width - 4.5 * mm, size=size, color=color)
        y -= h + 3.2
    return y


def label(c, x, y, text, color):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold", 7)
    c.drawString(x, y, text.upper())


def field(c, name, x, y, w, h, color, size=13, value="", tooltip=""):
    c.acroForm.textfield(name=name, tooltip=tooltip or name, x=x, y=y, width=w, height=h, value=value,
                         fontName="Helvetica", fontSize=size, textColor=color, borderWidth=0,
                         borderColor=None, fillColor=None, forceBorder=False)


def line_field(c, name, x, y, w, caption, line_color, cap_color, text_color, size=13, value="", h=8 * mm):
    """Eingabefeld mit Linie und Beschriftung darunter."""
    field(c, name, x, y + 0.6 * mm, w, h, text_color, size, value, caption)
    c.setStrokeColor(line_color)
    c.setLineWidth(0.7)
    c.line(x, y, x + w, y)
    label(c, x, y - 3.6 * mm, caption, cap_color)


def validity(c, x, y, w, text_color, line_color, cap_color, box_color):
    """Gültigkeit: befristet bis [Datum] ODER unbefristet."""
    label(c, x, y + 11.5 * mm, "Gültigkeit", cap_color)
    c.acroForm.checkbox(name="befristet", tooltip="befristet", x=x, y=y + 3.2 * mm, size=4.2 * mm, checked=False,
                        buttonStyle="check", borderColor=box_color, fillColor=None, textColor=box_color,
                        borderWidth=0.9, forceBorder=True)
    c.setFillColor(text_color)
    c.setFont("Helvetica", 9)
    c.drawString(x + 6 * mm, y + 4.4 * mm, "befristet bis")
    fx = x + 6 * mm + c.stringWidth("befristet bis", "Helvetica", 9) + 2 * mm
    field(c, "gueltig_bis", fx, y + 3 * mm, x + w - fx, 6 * mm, text_color, 11, "", "Gültig bis (TT.MM.JJJJ)")
    c.setStrokeColor(line_color)
    c.setLineWidth(0.7)
    c.line(fx, y + 3.4 * mm, x + w, y + 3.4 * mm)
    c.acroForm.checkbox(name="unbefristet", tooltip="unbefristet", x=x, y=y - 3.6 * mm, size=4.2 * mm, checked=False,
                        buttonStyle="check", borderColor=box_color, fillColor=None, textColor=box_color,
                        borderWidth=0.9, forceBorder=True)
    c.setFillColor(text_color)
    c.setFont("Helvetica", 9)
    c.drawString(x + 6 * mm, y - 2.4 * mm, "unbefristet (ohne Ablaufdatum)")


def signature(c, x, y, w, line_color, cap_color, text_color):
    c.setStrokeColor(line_color)
    c.setLineWidth(0.7)
    c.line(x, y, x + w, y)
    label(c, x, y - 3.6 * mm, "Unterschrift Aussteller", cap_color)
    c.setFillColor(text_color)
    c.setFont("Helvetica", 8)
    c.drawString(x, y - 8 * mm, f"{site['owner']} · {site['name']}")


def footer_text():
    return f"{site['address']}  ·  {site['email']}  ·  {site['phoneDisplay']}  ·  besaitungsservice.aschke.net"


# --------------------------------------------------------------------------
# Entwurf 10 – „Nachtblau“ mit Logos
# --------------------------------------------------------------------------
def design_nachtblau(path):
    w, h = landscape(A4)
    c = rl_canvas.Canvas(str(path), pagesize=(w, h))
    c.setTitle("Gutschein – Aschke Besaitungsservice (Entwurf 10: Nachtblau)")
    c.setAuthor(site["owner"])
    c.setFillColor(NAVY)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    brand_logos(c, 0, 0, w, h, colors.white, 0.12, background=NAVY)
    c.setFillColor(ORANGE)
    c.rect(0, h - 4 * mm, w, 4 * mm, stroke=0, fill=1)
    c.rect(0, 0, w, 1.6 * mm, stroke=0, fill=1)
    # Rahmen mit Eckakzenten
    m = 9 * mm
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.roundRect(m, m, w - 2 * m, h - 2 * m - 4 * mm, 4 * mm, stroke=1, fill=0)
    c.setStrokeColor(ORANGE)
    c.setLineWidth(2)
    L = 14 * mm
    top = h - m - 4 * mm
    for (cx, cy, dx, dy) in [(m, top, 1, -1), (w - m, top, -1, -1), (m, m, 1, 1), (w - m, m, -1, 1)]:
        c.line(cx, cy, cx + dx * L, cy)
        c.line(cx, cy, cx, cy + dy * L)
    # Kopf
    lw = 62 * mm
    lh = lw * 314 / 534
    draw_svg(c, LOGO, 18 * mm, h - 14 * mm - lh, lw)
    qr_links(c, (87 * mm, 156 * mm), (150 * mm, 156 * mm))
    c.setFillColor(ORANGE)
    c.setFont("Sansation", 44)
    c.drawRightString(w - 18 * mm, h - 33 * mm, "GUTSCHEIN")
    c.setFillColor(SILVER)
    c.setFont("Sansation", 11)
    c.drawRightString(w - 18 * mm, h - 41 * mm, "Tension your tennis – ein Geschenk für dein Spiel")
    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.line(18 * mm, h - 14 * mm - lh - 4 * mm, w - 18 * mm, h - 14 * mm - lh - 4 * mm)

    # Felder
    lx, lw2 = 18 * mm, 150 * mm
    rx, rw = 182 * mm, w - 18 * mm - 182 * mm
    y = 126 * mm
    line_field(c, "beschenkte", lx, y, lw2, "Für (Name der beschenkten Person)", LINE, SILVER, LIGHT, 15)
    line_field(c, "wert", lx, y - 18 * mm, lw2, "Wert / Leistung",
               LINE, SILVER, LIGHT, 15, "Gültig für alle Leistungen")
    line_field(c, "schenkende", lx, y - 36 * mm, lw2, "Von (schenkende Person)", LINE, SILVER, LIGHT, 15)
    line_field(c, "datum", rx, y, rw, "Datum der Ausstellung", LINE, SILVER, LIGHT, 13)
    line_field(c, "nummer", rx, y - 18 * mm, rw, "Gutschein-Nr.", LINE, SILVER, LIGHT, 13)
    validity(c, rx, y - 41 * mm, rw, LIGHT, LINE, SILVER, ORANGE)

    # Bedingungen + Unterschrift
    conditions(c, lx, 70 * mm, 190 * mm, SILVER, ORANGE)
    signature(c, 222 * mm, 36 * mm, w - 18 * mm - 222 * mm, SILVER, SILVER, LIGHT)
    ersa_badge(c, w - 18 * mm - 38 * mm, 52 * mm, fill=LIGHT)
    c.setFillColor(SILVER)
    c.setFont("Helvetica", 7)
    c.drawCentredString(w / 2, 12.5 * mm, footer_text())
    c.save()


# --------------------------------------------------------------------------
# Entwurf 11 – „Papier & Navy“ mit Logos
# --------------------------------------------------------------------------
def design_papier(path, logo_alpha=0.07, number=11):
    w, h = A4
    c = rl_canvas.Canvas(str(path), pagesize=(w, h))
    c.setTitle(f"Gutschein – Aschke Besaitungsservice (Entwurf {number}: Papier & Navy)")
    c.setAuthor(site["owner"])
    c.setFillColor(PAPER)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    band = 62 * mm
    brand_logos(c, 0, 11 * mm, w, h - band, NAVY, logo_alpha, background=PAPER)
    # Kopfband
    c.setFillColor(NAVY)
    c.rect(0, h - band, w, band, stroke=0, fill=1)
    c.setFillColor(ORANGE)
    c.rect(0, h - band - 1.6 * mm, w, 1.6 * mm, stroke=0, fill=1)
    lw = 70 * mm
    lh = lw * 314 / 534
    draw_svg(c, LOGO, (w - lw) / 2, h - 6 * mm - lh, lw)
    # Links und rechts des Logos bleiben die QR-Codes frei vom Titel.
    qr_links(c, (15 * mm, 250 * mm), (172 * mm, 250 * mm))
    # Titel
    c.setFillColor(INK)
    c.setFont("Sansation", 40)
    c.drawCentredString(w / 2, h - band - 22 * mm, "GUTSCHEIN")
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1.2)
    c.line(w / 2 - 14 * mm, h - band - 27 * mm, w / 2 + 14 * mm, h - band - 27 * mm)
    c.setFillColor(GREY)
    c.setFont("Sansation", 10.5)
    c.drawCentredString(w / 2, h - band - 34 * mm, "für alle Leistungen des Aschke Besaitungsservice")

    lx, fw = 22 * mm, w - 44 * mm
    y = h - band - 56 * mm
    line_field(c, "beschenkte", lx, y, fw, "Für (Name der beschenkten Person)", colors.HexColor("#c9ccda"), GREY, INK, 15)
    line_field(c, "wert", lx, y - 18 * mm, fw, "Wert / Leistung", colors.HexColor("#c9ccda"), GREY, INK, 15,
               "Gültig für alle Leistungen")
    line_field(c, "schenkende", lx, y - 36 * mm, fw, "Von (schenkende Person)", colors.HexColor("#c9ccda"), GREY, INK, 15)
    half = (fw - 10 * mm) / 2
    line_field(c, "datum", lx, y - 54 * mm, half, "Datum der Ausstellung", colors.HexColor("#c9ccda"), GREY, INK, 13)
    line_field(c, "nummer", lx + half + 10 * mm, y - 54 * mm, half, "Gutschein-Nr.", colors.HexColor("#c9ccda"), GREY, INK, 13)
    validity(c, lx, y - 80 * mm, half + 20 * mm, INK, colors.HexColor("#c9ccda"), GREY, NAVY)
    signature(c, lx + fw - 66 * mm, y - 76 * mm, 66 * mm, colors.HexColor("#c9ccda"), GREY, INK)

    # Bedingungen in Karte
    cy = 20 * mm
    ch = 54 * mm
    c.setFillColor(colors.white)
    c.setStrokeColor(colors.HexColor("#e2dfd6"))
    c.setLineWidth(0.6)
    c.roundRect(lx - 4 * mm, cy, fw + 8 * mm, ch, 3 * mm, stroke=1, fill=1)
    c.setFillColor(ORANGE)
    c.rect(lx - 4 * mm, cy + 6 * mm, 1.2 * mm, ch - 12 * mm, stroke=0, fill=1)
    conditions(c, lx + 2 * mm, cy + ch - 5 * mm, fw - 4 * mm, GREY, INK, size=7.2)
    ersa_badge(c, 18 * mm, 76.5 * mm, 26 * mm)
    # Fuß
    c.setFillColor(NAVY)
    c.rect(0, 0, w, 11 * mm, stroke=0, fill=1)
    c.setFillColor(SILVER)
    c.setFont("Helvetica", 7)
    c.drawCentredString(w / 2, 4.2 * mm, footer_text())
    c.save()


# --------------------------------------------------------------------------
# Entwurf 12 – „Ticket“ mit Logos
# --------------------------------------------------------------------------
def design_ticket(path, logo_alpha=0.07, number=12):
    w, h = landscape(A4)
    c = rl_canvas.Canvas(str(path), pagesize=(w, h))
    c.setTitle(f"Gutschein – Aschke Besaitungsservice (Entwurf {number}: Ticket)")
    c.setAuthor(site["owner"])
    c.setFillColor(LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    pw = 88 * mm
    brand_logos(c, pw, 0, w, h, NAVY, logo_alpha, background=LIGHT)
    # linkes dunkles Panel
    c.setFillColor(NAVY)
    c.rect(0, 0, pw, h, stroke=0, fill=1)
    c.setFillColor(ORANGE)
    c.rect(pw, 0, 2.2 * mm, h, stroke=0, fill=1)
    lw = 70 * mm
    lh = lw * 314 / 534
    draw_svg(c, LOGO, (pw - lw) / 2, h - 16 * mm - lh, lw)
    c.setFillColor(ORANGE)
    c.setFont("Sansation", 34)
    c.drawCentredString(pw / 2, h - 82 * mm, "GUTSCHEIN")
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1)
    c.line(pw / 2 - 12 * mm, h - 88 * mm, pw / 2 + 12 * mm, h - 88 * mm)
    c.setFillColor(SILVER)
    c.setFont("Sansation", 10)
    c.drawCentredString(pw / 2, h - 96 * mm, "Tension your tennis.")
    c.drawCentredString(pw / 2, h - 102 * mm, "Elevate your game.")
    # Bedingungen im Panel
    conditions(c, 12 * mm, 90 * mm - 4 * mm, pw - 22 * mm, SILVER, ORANGE, size=6.4)
    # rechte Seite
    rx = pw + 2.2 * mm + 14 * mm
    rw = w - rx - 14 * mm
    c.setFillColor(NAVY)
    c.setFont("Sansation", 11)
    c.drawString(rx, h - 20 * mm, "Ein Geschenk für alle Leistungen")
    qr_links(c, (250 * mm, 176 * mm), (250 * mm, 20 * mm))
    c.setFillColor(GREY)
    c.setFont("Helvetica", 8.5)
    c.drawString(rx, h - 26 * mm, "Besaitung · Griffbänder · Schlägertuning · Vermessung")
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1.2)
    c.line(rx, h - 31 * mm, rx + 22 * mm, h - 31 * mm)
    lc = colors.HexColor("#b7bbcf")
    y = h - 56 * mm
    line_field(c, "beschenkte", rx, y, rw, "Für (Name der beschenkten Person)", lc, GREY, INK, 16)
    line_field(c, "wert", rx, y - 22 * mm, rw, "Wert / Leistung", lc, GREY, INK, 16, "Gültig für alle Leistungen")
    line_field(c, "schenkende", rx, y - 44 * mm, rw, "Von (schenkende Person)", lc, GREY, INK, 16)
    half = (rw - 10 * mm) / 2
    line_field(c, "datum", rx, y - 66 * mm, half, "Datum der Ausstellung", lc, GREY, INK, 13)
    line_field(c, "nummer", rx + half + 10 * mm, y - 66 * mm, half, "Gutschein-Nr.", lc, GREY, INK, 13)
    validity(c, rx, y - 92 * mm, half + 12 * mm, INK, lc, GREY, NAVY)
    signature(c, rx + rw - 68 * mm, y - 88 * mm, 68 * mm, lc, GREY, INK)
    ersa_badge(c, (pw - 34 * mm) / 2, 9 * mm, 34 * mm)
    c.setFillColor(GREY)
    c.setFont("Helvetica", 6.8)
    c.drawString(rx, 8 * mm, footer_text())
    c.save()


if __name__ == "__main__":
    from build_gutschein_geschenk import design_geschenk

    designs = [
        (design_geschenk, "Gutschein_Entwurf5_Geschenkband.pdf"),
        (design_nachtblau, "Gutschein_Entwurf10_Nachtblau_Logos.pdf"),
        (design_papier, "Gutschein_Entwurf11_Papier_Logos.pdf"),
        (design_ticket, "Gutschein_Entwurf12_Ticket_Logos.pdf"),
        (lambda path: design_papier(path, logo_alpha=0.12, number=13),
         "Gutschein_Entwurf13_Papier_Logos_dunkler.pdf"),
        (lambda path: design_ticket(path, logo_alpha=0.12, number=14),
         "Gutschein_Entwurf14_Ticket_Logos_dunkler.pdf"),
    ]
    for design, filename in designs:
        design(OUTDIR / filename)
    with ZipFile(OUTDIR / "gutscheine.zip", "w", ZIP_DEFLATED) as archive:
        for _, filename in designs:
            archive.write(OUTDIR / filename, f"gutscheine/{filename}")
    print("OK:", *(name for _, name in designs), "gutscheine.zip")
