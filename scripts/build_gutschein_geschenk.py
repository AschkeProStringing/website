#!/usr/bin/env python3
"""Entwurf 5: Geschenkband mit dezenten Herstellerlogos."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

import build_gutschein as g


def glass(c, x, y, w, h, r=6 * mm, alpha=0.9):
    c.saveState()
    c.setFillColor(g.NAVY0)
    c.setFillAlpha(alpha)
    c.roundRect(x, y, w, h, r, stroke=0, fill=1)
    c.restoreState()
    c.setStrokeColor(g.ORANGE)
    c.setLineWidth(1)
    c.roundRect(x, y, w, h, r, stroke=1, fill=0)


def pill(c, name, x, y, w, caption, size=14, value="", h=11 * mm):
    g.label(c, x + 3 * mm, y + h + 1.6 * mm, caption, g.ORANGE)
    c.setFillColor(g.NAVY2)
    c.setStrokeColor(g.LINE)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, h / 2, stroke=1, fill=1)
    g.field(c, name, x + 4 * mm, y + 1.2 * mm, w - 8 * mm, h - 2.4 * mm,
            g.LIGHT, size, value, caption)


def validity_pill(c, x, y, w):
    g.label(c, x + 3 * mm, y + 12.5 * mm, "Gültigkeit", g.ORANGE)
    c.acroForm.checkbox(name="befristet", tooltip="befristet", x=x + 3 * mm, y=y + 6.2 * mm, size=4.4 * mm,
                        buttonStyle="check", borderColor=g.ORANGE, fillColor=None, textColor=g.ORANGE,
                        borderWidth=0.9, forceBorder=True)
    c.setFillColor(g.LIGHT)
    c.setFont("Helvetica", 9)
    c.drawString(x + 9.5 * mm, y + 7.4 * mm, "befristet bis")
    fx = x + 9.5 * mm + c.stringWidth("befristet bis", "Helvetica", 9) + 3 * mm
    c.setFillColor(g.NAVY2)
    c.setStrokeColor(g.LINE)
    c.roundRect(fx, y + 4.6 * mm, x + w - fx, 7.8 * mm, 3.9 * mm, stroke=1, fill=1)
    g.field(c, "gueltig_bis", fx + 3 * mm, y + 5.2 * mm, x + w - fx - 6 * mm, 6.6 * mm,
            g.LIGHT, 11, "", "Gültig bis (TT.MM.JJJJ)")
    c.acroForm.checkbox(name="unbefristet", tooltip="unbefristet", x=x + 3 * mm, y=y - 0.4 * mm, size=4.4 * mm,
                        buttonStyle="check", borderColor=g.ORANGE, fillColor=None, textColor=g.ORANGE,
                        borderWidth=0.9, forceBorder=True)
    c.setFillColor(g.LIGHT)
    c.drawString(x + 9.5 * mm, y + 0.8 * mm, "unbefristet (ohne Ablaufdatum)")


def design_geschenk(path):
    w, h = A4
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle("Gutschein – Aschke Besaitungsservice (Entwurf 5: Geschenkband)")
    c.setAuthor(g.site["owner"])
    start = colors.HexColor("#232b57")
    for i in range(60):
        t = i / 59
        c.setFillColorRGB(*(a + (b - a) * t for a, b in zip(start.rgb(), g.NAVY0.rgb())))
        c.rect(0, h * i / 60, w, h / 60 + 0.5, stroke=0, fill=1)
    g.brand_logos(c, 0, 0, w, h, colors.white, 0.12)

    bx = w / 2 - 9 * mm
    c.setFillColor(g.ORANGE)
    c.rect(bx, 0, 18 * mm, h, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#d9822a"))
    c.rect(bx, 0, 2 * mm, h, stroke=0, fill=1)
    by = h - 24 * mm
    for sx in (-1, 1):
        p = c.beginPath()
        p.moveTo(w / 2, by)
        p.curveTo(w / 2 + sx * 30 * mm, by + 40 * mm, w / 2 + sx * 62 * mm, by + 4 * mm, w / 2 + sx * 22 * mm, by - 12 * mm)
        p.curveTo(w / 2 + sx * 12 * mm, by - 16 * mm, w / 2 + sx * 5 * mm, by - 6 * mm, w / 2, by)
        c.setFillColor(g.ORANGE)
        c.setStrokeColor(colors.HexColor("#d9822a"))
        c.setLineWidth(1.2)
        c.drawPath(p, stroke=1, fill=1)
    c.setFillColor(colors.HexColor("#d9822a"))
    c.circle(w / 2, by - 1 * mm, 8 * mm, stroke=0, fill=1)
    c.setFillColor(g.ORANGE)
    c.circle(w / 2, by + 0.5 * mm, 7 * mm, stroke=0, fill=1)
    g.qr_links(c, (16 * mm, 209 * mm), (171 * mm, 209 * mm))
    g.ersa_badge(c, w - 16 * mm - 34 * mm, h - 16 * mm - 22 * mm, 34 * mm, fill=g.LIGHT)
    lw = 74 * mm
    glass(c, w / 2 - 50 * mm, h - 146 * mm, 100 * mm, 88 * mm, 5 * mm)
    g.draw_svg(c, g.LOGO, w / 2 - lw / 2, h - 108 * mm, lw)
    c.setFillColor(g.LIGHT)
    c.setFont("Sansation", 36)
    c.drawCentredString(w / 2, h - 125 * mm, "GUTSCHEIN")
    c.setFillColor(g.ORANGE)
    c.setFont("Sansation", 12)
    c.drawCentredString(w / 2, h - 135 * mm, "Ein Geschenk für alle Leistungen")
    gx, gw = 18 * mm, w - 36 * mm
    glass(c, gx, 76 * mm, gw, 68 * mm)
    pill(c, "beschenkte", gx + 8 * mm, 124 * mm, gw - 16 * mm, "Für (Name der beschenkten Person)", 14)
    pill(c, "schenkende", gx + 8 * mm, 104 * mm, gw - 16 * mm, "Von (schenkende Person)", 14)
    qw = (gw - 24 * mm) / 3
    pill(c, "wert", gx + 8 * mm, 84 * mm, qw * 1.4, "Wert / Leistung", 12, "Alle Leistungen")
    pill(c, "datum", gx + 12 * mm + qw * 1.4, 84 * mm, qw * .85, "Datum", 12)
    pill(c, "nummer", gx + 16 * mm + qw * 2.25, 84 * mm, qw * .75, "Nr.", 12)
    glass(c, gx, 10 * mm, gw, 62 * mm)
    validity_pill(c, gx + 6 * mm, 56 * mm, 78 * mm)
    g.signature(c, w - 18 * mm - 76 * mm, 60 * mm, 66 * mm, g.ORANGE, g.SILVER, g.LIGHT)
    g.conditions(c, 24 * mm, 46 * mm, w - 48 * mm, g.SILVER, g.ORANGE, size=6.4)
    c.setFillColor(g.NAVY0)
    c.rect(0, 0, w, 9 * mm, stroke=0, fill=1)
    c.setFillColor(g.SILVER)
    c.setFont("Helvetica", 6.6)
    c.drawCentredString(w / 2, 4.5 * mm, g.footer_text())
    c.save()
