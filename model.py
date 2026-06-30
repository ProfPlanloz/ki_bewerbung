# model.py
import json
import os
import base64
import io
from xml.sax.saxutils import escape as _xml_escape
import config

# reportlab ist optional und wird nur für den PDF-Export benötigt.
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, Image, HRFlowable)
    REPORTLAB_AVAILABLE = True
    _PDF_PRIMARY = colors.HexColor("#2563EB")
    _PDF_DARK = colors.HexColor("#111827")
    _PDF_GRAY = colors.HexColor("#4B5563")
    _PDF_LIGHT = colors.HexColor("#D1D5DB")
except ImportError:
    REPORTLAB_AVAILABLE = False


def _esc(text):
    """Escapet &, <, > für reportlab-Paragraphen."""
    return _xml_escape(str(text if text is not None else ""))

class CVModel:
    """Verwaltet alle Daten, Speichern, Laden und den Markdown-Export."""
    def __init__(self):
        self.data = self._get_empty_data()

    def _get_empty_data(self):
        return {
            "personal": {"name": "", "profession": "", "email": "", "phone": "", "address": "", "birthdate": "", "website": "", "profile": "", "photo": ""},
            "experience": [], "education": [], "skills": [], "languages": []
        }

    def load_demo_data(self):
        self.data = {
            "personal": {
                "name": "Maria Schmitz", "profession": "Projektleiterin IT & Scrum Master", "email": "maria.schmitz@example.com",
                "phone": "+49 (0) 171 9876543", "address": "Rheinstraße 45, 50676 Köln", "birthdate": "28. März 1988 in Bonn",
                "website": "linkedin.com/in/maria-schmitz-pm",
                "profile": "Erfahrene IT-Projektleiterin mit Leidenschaft für agile Methoden und agile Transformation. Mehrjährige Erfahrung in der Steuerung komplexer Software-Projekte mit disziplinübergreifenden Teams von bis zu 15 Personen.",
                "photo": ""
            },
            "experience": [
                {"role": "Senior IT-Projektleiterin", "company": "TechSolutions GmbH, Köln", "period": "04/2022 - heute", "desc": "- Erfolgreiche Leitung von 4 agilen Software-Entwicklungsprojekten im Budgetbereich von 100k - 500k €.\n- Führung und Coaching von cross-funktionalen Scrum-Teams.\n- Enge Zusammenarbeit mit Stakeholdern sowie Implementierung agiler Praktiken zur Effizienzsteigerung (+20% schnellere Releases)."},
                {"role": "IT-Projektkoordinatorin", "company": "Global Logistics Corp, Düsseldorf", "period": "09/2018 - 03/2022", "desc": "- Unterstützung bei der Steuerung globaler Logistik-IT Rollouts.\n- Pflege der Projektdokumentation und Überwachung von Meilensteinen.\n- Organisation und Moderation internationaler Teammeetings in englischer Sprache."}
            ],
            "education": [
                {"degree": "Master of Science - Wirtschaftsinformatik", "institution": "Universität zu Köln", "period": "10/2014 - 03/2017", "desc": "- Studienschwerpunkte: IT-Management, Agiles Projektmanagement.\n- Masterarbeit: Evaluation agiler Frameworks in Konzernstrukturen (Note: 1,3)."},
                {"degree": "Bachelor of Science - Angewandte Informatik", "institution": "Hochschule Bonn-Rhein-Sieg", "period": "10/2010 - 08/2014", "desc": "- Studienschwerpunkte: Software Engineering, Datenbanken.\n- Note des Bachelorabschlusses: 1,8."}
            ],
            "skills": [
                {"name": "Scrum / Kanban", "level": "Experte"}, {"name": "Jira & Confluence", "level": "Hervorragend"},
                {"name": "Projektbudgetierung", "level": "Sehr Gut"}, {"name": "Python / SQL", "level": "Gut"}
            ],
            "languages": [
                {"name": "Deutsch", "level": "C2 (Muttersprachlich)"}, {"name": "Englisch", "level": "C1 (Fachkundig)"},
                {"name": "Spanisch", "level": "A2 (Grundkenntnisse)"}
            ]
        }

    def update_personal_data(self, personal_dict):
        self.data["personal"].update(personal_dict)

    def save_to_json(self, filepath):
        with open(filepath, 'w', encoding='utf-8') as f: json.dump(self.data, f, ensure_ascii=False, indent=4)

    def load_from_json(self, filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)
            if "personal" in loaded_data: self.data = loaded_data
            else: raise ValueError("Ungültiges Format des geladenen Entwurfs.")

    def _generate_timeline_md(self, section_name):
        items = self.data[section_name]
        if not items: return "Keine Angaben vorhanden."
        md_lines = []
        for item in items:
            title = item.get("role", item.get("degree", ""))
            org = item.get("company", item.get("institution", ""))
            period = item.get("period", "")
            desc_raw = item.get("desc", "")
            md_lines.append(f"### {title}\n*{org}* | **{period}**\n")
            if desc_raw:
                lines = [line.strip() for line in desc_raw.split('\n') if line.strip()]
                for line in lines: md_lines.append(f"- {line.lstrip('-*• ')}")
            md_lines.append("")
        return "\n".join(md_lines).strip()

    def export_to_markdown(self, filepath):
        pers = self.data["personal"]
        if not pers["name"]: raise ValueError("Bitte trage mindestens einen Namen unter 'Persönliches' ein!")

        web_sec = f"- **Webseite / Portfolio:** {pers['website']}" if pers["website"] else ""
        prof_sec = f"## Kurzprofil\n{pers['profile']}\n\n---" if pers["profile"] else ""
        photo_sec = self._export_photo(filepath, pers.get("photo", ""))
        skills_md = "\n".join([f"- **{s['name']}** – {s['level']}" for s in self.data["skills"]]) if self.data["skills"] else "Keine Angaben"
        langs_md = "\n".join([f"- **{l['name']}** – {l['level']}" for l in self.data["languages"]]) if self.data["languages"] else "Keine Angaben"
        exp_md = self._generate_timeline_md("experience")
        edu_md = self._generate_timeline_md("education")

        filled_md = config.MARKDOWN_TEMPLATE.format(
            name=pers["name"], profession=pers["profession"] if pers["profession"] else "Lebenslauf",
            email=pers["email"] if pers["email"] else "nicht angegeben", phone=pers["phone"] if pers["phone"] else "nicht angegeben",
            address=pers["address"] if pers["address"] else "nicht angegeben", birthdate=pers["birthdate"] if pers["birthdate"] else "nicht angegeben",
            website_section=web_sec, profile_section=prof_sec, skills_md=skills_md, languages_md=langs_md,
            experience_md=exp_md, education_md=edu_md, photo_section=photo_sec
        )
        with open(filepath, 'w', encoding='utf-8') as f: f.write(filled_md)

    def _export_photo(self, md_filepath, photo_b64):
        """Schreibt das Bewerbungsfoto als Datei neben die .md und liefert den Markdown-Abschnitt.

        Gibt "" zurück, wenn kein Foto vorhanden ist. Das Bild wird relativ
        referenziert, damit der Lebenslauf samt Foto portabel bleibt.
        """
        if not photo_b64:
            return ""
        try:
            raw = base64.b64decode(photo_b64)
        except Exception:
            return ""
        if raw[:2] == b"\xff\xd8":
            ext = "jpg"
        elif raw[:8] == b"\x89PNG\r\n\x1a\n":
            ext = "png"
        elif raw[:6] in (b"GIF87a", b"GIF89a"):
            ext = "gif"
        else:
            ext = "img"
        stem = os.path.splitext(os.path.basename(md_filepath))[0]
        img_name = f"{stem}_foto.{ext}"
        img_path = os.path.join(os.path.dirname(os.path.abspath(md_filepath)), img_name)
        with open(img_path, "wb") as imgf:
            imgf.write(raw)
        return f"![Bewerbungsfoto]({img_name})\n\n"

    # --- PDF-Export ----------------------------------------------------
    def export_to_pdf(self, filepath):
        if not REPORTLAB_AVAILABLE:
            raise RuntimeError("Das Paket 'reportlab' ist nicht installiert (pip install reportlab).")
        pers = self.data["personal"]
        if not pers["name"]:
            raise ValueError("Bitte trage mindestens einen Namen unter 'Persönliches' ein!")

        doc = SimpleDocTemplate(
            filepath, pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.6 * cm, bottomMargin=1.6 * cm,
            title=f"Lebenslauf {pers['name']}", author=pers["name"])
        st = self._pdf_styles()
        story = []

        # Kopfbereich: Name/Beruf links, Foto rechts
        head_left = [Paragraph(_esc(pers["name"]), st["Name"])]
        if pers["profession"]:
            head_left.append(Paragraph(_esc(pers["profession"]), st["Subtitle"]))
        photo = self._pdf_photo(pers.get("photo", ""))
        if photo is not None:
            head = Table([[head_left, photo]], colWidths=[doc.width - 3.4 * cm, 3.4 * cm])
            head.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(head)
        else:
            story.extend(head_left)
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=1.2, color=_PDF_PRIMARY))
        story.append(Spacer(1, 10))

        # Kontakt
        contact = [("E-Mail", pers["email"]), ("Telefon", pers["phone"]), ("Adresse", pers["address"]),
                   ("Geburtsdatum", pers["birthdate"]), ("Webseite", pers["website"])]
        rows = [[Paragraph(f"<b>{_esc(lbl)}</b>", st["Body"]), Paragraph(_esc(val), st["Body"])]
                for lbl, val in contact if val]
        if rows:
            story += self._pdf_heading("Kontakt", st)
            tbl = Table(rows, colWidths=[3.5 * cm, doc.width - 3.5 * cm])
            tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                     ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                     ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
            story.append(tbl)
            story.append(Spacer(1, 8))

        # Kurzprofil
        if pers["profile"]:
            story += self._pdf_heading("Kurzprofil", st)
            story.append(Paragraph(_esc(pers["profile"]), st["Body"]))
            story.append(Spacer(1, 8))

        # Berufserfahrung / Ausbildung
        if self.data["experience"]:
            story += self._pdf_heading("Berufserfahrung", st)
            story += self._pdf_timeline(self.data["experience"], "role", "company", st)
        if self.data["education"]:
            story += self._pdf_heading("Ausbildung", st)
            story += self._pdf_timeline(self.data["education"], "degree", "institution", st)

        # Fähigkeiten + Sprachen nebeneinander
        skills, langs = self.data["skills"], self.data["languages"]
        if skills or langs:
            story += self._pdf_heading("Fähigkeiten & Sprachen", st)
            left = [Paragraph("<b>Fähigkeiten</b>", st["Body"])] + self._pdf_bullets(skills, st)
            right = [Paragraph("<b>Sprachen</b>", st["Body"])] + self._pdf_bullets(langs, st)
            grid = Table([[left, right]], colWidths=[doc.width / 2.0, doc.width / 2.0])
            grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                      ("LEFTPADDING", (0, 0), (0, 0), 0),
                                      ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
            story.append(grid)

        doc.build(story)

    def _pdf_styles(self):
        return {
            "Name": ParagraphStyle("Name", fontName="Helvetica-Bold", fontSize=22,
                                   textColor=_PDF_PRIMARY, leading=24, spaceAfter=2, alignment=TA_LEFT),
            "Subtitle": ParagraphStyle("Subtitle", fontName="Helvetica", fontSize=12,
                                       textColor=_PDF_GRAY, leading=15),
            "Section": ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=12.5,
                                      textColor=_PDF_PRIMARY, leading=15),
            "Body": ParagraphStyle("Body", fontName="Helvetica", fontSize=10,
                                   textColor=_PDF_DARK, leading=14),
            "EntryTitle": ParagraphStyle("EntryTitle", fontName="Helvetica-Bold", fontSize=11,
                                         textColor=_PDF_DARK, leading=14, keepWithNext=True),
            "EntryMeta": ParagraphStyle("EntryMeta", fontName="Helvetica", fontSize=9.5,
                                        textColor=_PDF_GRAY, leading=13, spaceAfter=2, keepWithNext=True),
            "Bullet": ParagraphStyle("Bullet", fontName="Helvetica", fontSize=10,
                                     textColor=_PDF_DARK, leading=14, leftIndent=10, spaceAfter=1),
        }

    def _pdf_heading(self, title, st):
        return [Spacer(1, 2), Paragraph(_esc(title), st["Section"]),
                HRFlowable(width="100%", thickness=0.6, color=_PDF_LIGHT, spaceBefore=2, spaceAfter=6)]

    def _pdf_timeline(self, items, title_key, org_key, st):
        out = []
        for item in items:
            out.append(Paragraph(_esc(item.get(title_key, "")), st["EntryTitle"]))
            parts = []
            if item.get(org_key):
                parts.append(f"<i>{_esc(item[org_key])}</i>")
            if item.get("period"):
                parts.append(f"<b>{_esc(item['period'])}</b>")
            if parts:
                out.append(Paragraph(" | ".join(parts), st["EntryMeta"]))
            desc = item.get("desc", "")
            if desc:
                for line in [l.strip() for l in desc.split("\n") if l.strip()]:
                    out.append(Paragraph("- " + _esc(line.lstrip("-*\u2022 ").strip()), st["Bullet"]))
            out.append(Spacer(1, 8))
        return out

    def _pdf_bullets(self, items, st):
        if not items:
            return [Paragraph("Keine Angaben", st["Body"])]
        return [Paragraph(f"- <b>{_esc(i['name'])}</b> \u2013 {_esc(i['level'])}", st["Bullet"]) for i in items]

    def _pdf_photo(self, photo_b64):
        if not photo_b64:
            return None
        try:
            raw = base64.b64decode(photo_b64)
            iw, ih = ImageReader(io.BytesIO(raw)).getSize()
            w = 3.0 * cm
            h = w * ih / iw
            if h > 3.8 * cm:
                h = 3.8 * cm
                w = h * iw / ih
            return Image(io.BytesIO(raw), width=w, height=h)
        except Exception:
            return None