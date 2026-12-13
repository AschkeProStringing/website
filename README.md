# Aschke Besaitungsservice – Website

Statische Website (HTML/CSS/JS, kein Build-Schritt) für GitHub Pages. Das Angebots-PDF wird bei jedem Push automatisch aus den Produktdaten erzeugt.

## Produkte pflegen

### Neue Produkte / Bilder melden (Vorlage)

Formlos reicht – am einfachsten eine Zeile pro Produkt, Bilder dazu hochladen (Dateiname = Produktname):

```
Kategorie | Unterkategorie | Marke | Name inkl. Stärke | Farbe | Material | Form | Preis | Besonderheiten
Saitenrolle | Polyester | Yonex | Poly Tour Pro 1.30 | gelb | Polyester | pentagonal | 23 | Kontrolle, Haltbarkeit
```

* Pflicht: Kategorie, Marke, Name, Preis. Alles andere (Farbe, Material, Form, Tags, Bestand) ist optional.
* Fehlende Bilder: nur hochladen und dazusagen, zu welchem Produkt sie gehören (Produktbild bzw. Strukturbild).
* Nicht mehr verfügbar: einfach den Produktnamen nennen (wird auf Bestand 0 gesetzt und ausgeblendet) oder „entfernen“ (wird gelöscht).
* Preisänderungen: Produktname + neuer Preis.

Alle Produkte stehen in `data/products.json` (Website **und** PDF lesen dieselbe Datei). Alphabetisch sortiert wird automatisch – Reihenfolge in der Datei ist egal.

**Neues Produkt:** Bild(er) nach `assets/img/products/` (Strukturbild einer Saite nach `assets/img/structure/`), Eintrag in `products` ergänzen, dann `python scripts/products.py check` (löst Farben auf, sortiert, prüft Pflichtfelder und Bilder).

```json
{
  "id": "yonex-poly-tour-pro-1-30",
  "category": "saitenrollen-tennis",
  "sub": "Polyester",
  "brand": "Yonex",
  "name": "Yonex Poly Tour Pro 1.30",
  "color": "gelb",
  "material": "Polyester",
  "shape": "pentagonal",
  "price": 23,
  "tags": ["Kontrolle", "Haltbarkeit"],
  "image": "assets/img/products/yonex-poly-tour-pro-1-30.webp",
  "structureImage": "assets/img/structure/beispiel.webp"
}
```

* `category`: `id` aus `categories`. `sub`: Unterkategorie dieser Kategorie (Saiten: `Polyester`, `Polyamid`, `Naturdarm`; Griffbänder: `Basisgriffbänder`, `Overgrips`). Neue Unterkategorien unter `subcategories` der Kategorie anlegen.
* `color`: deutscher Farbname. Die echte Farbe (`colorHex`) wird aus `data/colors.json` ergänzt – unbekannte Farben dort eintragen oder einmalig `"colorCustom": "#aabbcc"` am Produkt setzen. Zweifarbig: `schwarz-gelb`.
* `material`: `Polyester`, `Polyamid` oder `Naturdarm`. `shape` (optional): `rund`, `pentagonal`, `hexagonal`, `heptagonal`, `octagonal`, `quadratisch`, `stern`, `strukturiert` – wird als Querschnitts-Symbol angezeigt. `structureImage` (optional): Bild des Saitenaufbaus (v. a. Multifilament).
* `thickness` optional (Griffbänder, z. B. `"1,90 mm"`, wird auf Kachel und im PDF angezeigt). `stock` optional (`0` = ausverkauft: standardmäßig auf der Seite ausgeblendet, per Filter "Ausverkauftes anzeigen" sichtbar; nicht im PDF). `tags`, `comment`, `weight`, `deposit`, `image` optional.
* Preise ändern = `price` anpassen.

**Produkt entfällt:** `python scripts/products.py remove ID [ID …]` – entfernt es aus Website und Angebot und löscht nicht mehr genutzte Bilder.

Commit auf `main` → Website **und** `AschkeBesaitungsserviceAngebot.pdf` werden automatisch neu veröffentlicht (Tab *Actions*); der Stand im PDF wird beim `check` aktualisiert.

## Anleitung für GitHub-Einsteiger: Produkt selbst hinzufügen

Ohne Installation, direkt im Browser:

1. **Bild hochladen:** Repository öffnen → Ordner `assets/img/products/` → **Add file → Upload files** → Bild hineinziehen (am besten `.webp` oder `.png`, Dateiname klein und ohne Leerzeichen, z. B. `yonex-poly-tour-pro-1-30.png`). Strukturbilder von Saiten kommen nach `assets/img/structure/`. Unten **Commit changes** klicken.
2. **Produkt eintragen:** Datei `data/products.json` öffnen → Stift-Symbol (*Edit this file*). Einen vorhandenen Eintrag (von `{` bis `}`) kopieren, direkt dahinter ein Komma setzen und die Kopie anpassen (`id`, `name`, `price`, `image` usw. – siehe Beispiel oben). Achtung: zwischen zwei Einträgen steht ein Komma, nach dem letzten nicht.
3. **Speichern (= pushen):** Oben rechts **Commit changes…**, kurze Beschreibung (z. B. „Neue Saite Yonex Poly Tour Pro 1.30“), **Commit directly to the main branch** → **Commit changes**.
4. **Ausverkauft:** im Eintrag `"stock": 0` ergänzen. **Preis ändern:** `price` anpassen. **Löschen:** den ganzen Eintrag entfernen.

Hinweise: Der Commit löst automatisch den Build aus (Tab *Actions*, grüner Haken = fertig). Dabei werden Farben ergänzt, alles alphabetisch sortiert und `AschkeBesaitungsserviceAngebot.pdf` neu erzeugt. Bei einem Tippfehler im JSON (fehlendes Komma/Anführungszeichen) schlägt der Build fehl (roter Haken) – dann den Eintrag korrigieren oder mir Bescheid geben. Mit Git auf dem eigenen Rechner: `git pull`, Dateien ändern, `python scripts/products.py check`, `git add -A`, `git commit -m "Text"`, `git push`.

## Weitere Inhalte

| Datei | Inhalt |
|---|---|
| `data/colors.json` | Farbnamen → Hex-Farben |
| `assets/img/site/logo.svg`, `icon.svg` | Logo/Icon (Schrift in Pfade umgewandelt) |
| `data/site.json` | Kontaktdaten, Dienstleistungspreise, Kulanz, Übergabearten (Website **und** PDF) |
| `index.html` | Startseite mit Texten |
| `anfrage.html` | Fragebogen für Neuaufträge (Versand per E-Mail/WhatsApp, kein Server nötig) |
| `impressum.html`, `datenschutz.html` | Rechtstexte |
| `assets/css/styles.css` | Design (Farben oben in `:root`, passend zum Logo) |

## Lokal ansehen / PDF bauen

```bash
python -m http.server 8000          # http://localhost:8000
pip install -r scripts/requirements.txt
python scripts/build_pdf.py         # erzeugt AschkeBesaitungsserviceAngebot.pdf
python scripts/build_gutschein.py   # erzeugt Gutschein-Entwürfe 5 und 10–14 in gutschein/
```

Die Gutscheine sind ausfüllbar und enthalten QR-Codes zum Angebots-PDF und zur Produktübersicht. Die hellen Varianten 13 und 14 haben gegenüber 11 und 12 um fünf Prozentpunkte dunklere Logos. Das ebenfalls erzeugte `gutschein/gutscheine.zip` enthält ausschließlich die sechs PDFs im Ordner `gutscheine/`. Die vorbereiteten Herstellerlogos liegen in `assets/img/brands/`.

## Vorschau ansehen (ohne Veröffentlichung)

* **Schnell:** Repo → *Code → Download ZIP*, entpacken, `index.html` doppelklicken (Daten sind in `data/data.js` eingebettet; das PDF liegt nur im Actions-Paket).
* **Komplett inkl. PDF:** Tab *Actions* → letzter Lauf → *Artifacts* → `website-vorschau` herunterladen, entpacken, `index.html` öffnen.

`data/data.js` wird von `python scripts/products.py check` automatisch erzeugt – nicht von Hand bearbeiten.

## Hosting

In einem öffentlichen Repo (z. B. `website`): *Settings → Pages → Source: GitHub Actions*; der Workflow veröffentlicht dann automatisch. In privaten Repos läuft nur der Vorschau-Teil. Eigene Domain optional unter *Custom domain*.
