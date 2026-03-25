"""
app/services/export_service.py — Generación de artefactos en PDF, PPTX, DOCX.
"""

import os
import json
import tempfile
from datetime import datetime
from pathlib import Path


class ExportService:

    def __init__(self, diagnostico_data: dict, proyecto_nombre: str):
        self.data   = diagnostico_data
        self.nombre = proyecto_nombre
        self.fecha  = datetime.now().strftime("%Y%m%d")

    # ─── PDF ──────────────────────────────────────────────────────────────

    def export_pdf(self, artefacto: str, destinatario: str) -> bytes:
        """Genera PDF usando WeasyPrint desde HTML."""
        try:
            from weasyprint import HTML, CSS
        except ImportError:
            raise RuntimeError("WeasyPrint no instalado: pip install weasyprint")

        html_content = self._build_html(artefacto, destinatario)
        css = CSS(string=self._pdf_css())
        pdf_bytes = HTML(string=html_content).write_pdf(stylesheets=[css])
        return pdf_bytes

    def _pdf_css(self) -> str:
        return """
        @page { margin: 2cm; size: A4; }
        body { font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 11pt; color: #1a1a1a; line-height: 1.6; }
        h1 { font-size: 22pt; font-weight: 600; color: #0f172a; border-bottom: 2px solid #3b82f6; padding-bottom: 8px; }
        h2 { font-size: 15pt; font-weight: 600; color: #1e3a5f; margin-top: 24px; }
        h3 { font-size: 12pt; font-weight: 600; color: #374151; }
        .header { background: #0f172a; color: white; padding: 20px; margin: -2cm -2cm 2cm; }
        .header h1 { color: white; border: none; font-size: 24pt; }
        .header .meta { color: #94a3b8; font-size: 10pt; margin-top: 4px; }
        .card { border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin: 12px 0; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 9pt; font-weight: 600; }
        .badge-alta { background: #fee2e2; color: #991b1b; }
        .badge-media { background: #fef3c7; color: #92400e; }
        .badge-baja { background: #d1fae5; color: #065f46; }
        .badge-confirmado { background: #d1fae5; color: #065f46; }
        .badge-probable { background: #dbeafe; color: #1e40af; }
        .badge-inferido { background: #f3f4f6; color: #6b7280; }
        table { width: 100%; border-collapse: collapse; margin: 12px 0; }
        th { background: #f1f5f9; padding: 8px 12px; text-align: left; font-size: 10pt; }
        td { padding: 8px 12px; border-bottom: 1px solid #f1f5f9; font-size: 10pt; }
        .quote { border-left: 3px solid #3b82f6; padding-left: 12px; color: #475569; font-style: italic; margin: 8px 0; }
        .footer { position: fixed; bottom: 0; font-size: 8pt; color: #9ca3af; border-top: 1px solid #e2e8f0; padding-top: 4px; }
        """

    def _build_html(self, artefacto: str, destinatario: str) -> str:
        builders = {
            "informe_ejecutivo":    self._html_informe_ejecutivo,
            "matriz_stakeholders":  self._html_stakeholders,
            "matriz_impacto":       self._html_matriz_impacto,
            "diagrama_madurez":     self._html_madurez,
            "mapa_asis":            self._html_mapa_asis,
            "estrategia_diagnostico": self._html_estrategia,
        }
        builder = builders.get(artefacto, self._html_generico)
        return builder(destinatario)

    def _html_informe_ejecutivo(self, destinatario: str) -> str:
        orch = json.loads(self.data.get("orquestador_json") or "{}")
        diag = orch.get("diagnostico_ejecutivo", {})
        dolores = json.loads(self.data.get("dolores_json") or "{}")
        iniciativas = json.loads(self.data.get("iniciativas_json") or "{}")

        dolores_list = dolores.get("dolores", [])
        altos = [d for d in dolores_list if d.get("severidad") == "Alta"]
        quick_wins = [i for i in iniciativas.get("iniciativas", []) if i.get("es_quick_win")]

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>Informe Ejecutivo — {self.nombre}</title></head><body>
<div class="header">
  <h1>Informe Ejecutivo de Diagnóstico</h1>
  <div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div>
</div>

<h2>Situación actual</h2>
<p>{diag.get("situacion_actual", "—")}</p>

<h2>Patrones detectados</h2>
<p>{diag.get("patrones_detectados", "—")}</p>

<h2>Hallazgos críticos</h2>
{"".join(f'''<div class="card">
  <strong>{d.get("descripcion","")}</strong>
  <span class="badge badge-alta">Alta</span>
  <div class="quote">&ldquo;{d.get("cita_textual","")}&rdquo;</div>
  <small>Área: {d.get("area","")} · Cuadrante: {d.get("cuadrante","")}</small>
</div>''' for d in altos[:5])}

<h2>Oportunidades priorizadas</h2>
<p>{diag.get("oportunidades_priorizadas", "—")}</p>

<h2>Quick wins identificados</h2>
{"".join(f'''<div class="card">
  <strong>{i.get("nombre","")}</strong>
  <div>{i.get("descripcion_ejecutiva","")}</div>
  <small>Esfuerzo: {i.get("esfuerzo_estimado","—")} · Tipo: {i.get("tipo_solucion","—")}</small>
</div>''' for i in quick_wins[:4])}

<h2>Próximos pasos</h2>
<p>{diag.get("proximos_pasos", "—")}</p>

<div class="footer">Transf-AI · Diagnóstico confidencial · {self.nombre}</div>
</body></html>"""

    def _html_stakeholders(self, destinatario: str) -> str:
        sh_data = json.loads(self.data.get("stakeholders_json") or "{}")
        stakeholders = sh_data.get("stakeholders", [])

        rows = "".join(f"""<tr>
            <td>{s.get("nombre","")}</td>
            <td>{s.get("rol_declarado","")}</td>
            <td><span class="badge badge-{'alta' if s.get('disposicion_al_cambio')=='Alta' else 'media' if s.get('disposicion_al_cambio')=='Media' else 'baja'}">{s.get("disposicion_al_cambio","")}</span></td>
            <td>{s.get("recomendacion_change_mgmt","")}</td>
        </tr>""" for s in stakeholders)

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Matriz Stakeholders</title></head><body>
<div class="header"><h1>Matriz de Stakeholders</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
<table><thead><tr><th>Nombre</th><th>Rol</th><th>Disposición</th><th>Recomendación</th></tr></thead>
<tbody>{rows}</tbody></table>
</body></html>"""

    def _html_matriz_impacto(self, destinatario: str) -> str:
        ini_data = json.loads(self.data.get("iniciativas_json") or "{}")
        roadmap  = ini_data.get("roadmap_sugerido", {})
        todas    = {i["id"]: i for i in ini_data.get("iniciativas", [])}

        def render_group(ids, titulo, color):
            items = [todas[i] for i in ids if i in todas]
            if not items:
                return ""
            return f"""<h3 style="color:{color}">{titulo}</h3>
{"".join(f'<div class="card"><strong>{i.get("nombre","")}</strong> · {i.get("tipo_solucion","")}<br><small>{i.get("descripcion_ejecutiva","")}</small></div>' for i in items)}"""

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Matriz de Impacto</title></head><body>
<div class="header"><h1>Roadmap de Iniciativas</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
{render_group(roadmap.get("quick_wins",[]), "Quick Wins — hacer ya", "#065f46")}
{render_group(roadmap.get("proyectos_estrategicos",[]), "Proyectos estratégicos", "#1e40af")}
{render_group(roadmap.get("pendientes_validacion",[]), "Pendientes de validación", "#92400e")}
</body></html>"""

    def _html_madurez(self, destinatario: str) -> str:
        madurez = json.loads(self.data.get("madurez_json") or "[]")
        if isinstance(madurez, dict):
            madurez = madurez.get("dimensiones", [])

        bars = ""
        for dim in madurez:
            pct = (dim.get("nivel_actual", 1) / 5) * 100
            pct_obj = (dim.get("nivel_objetivo", 5) / 5) * 100
            bars += f"""<div style="margin:12px 0">
  <div style="font-weight:600;margin-bottom:4px">{dim.get("nombre","")}</div>
  <div style="background:#f1f5f9;border-radius:4px;height:12px;position:relative">
    <div style="background:#e2e8f0;width:{pct_obj}%;height:100%;border-radius:4px;position:absolute"></div>
    <div style="background:#3b82f6;width:{pct}%;height:100%;border-radius:4px;position:absolute"></div>
  </div>
  <small style="color:#6b7280">Actual: {dim.get("nivel_actual",1)}/5 · Objetivo: {dim.get("nivel_objetivo",5)}/5</small>
  <p style="color:#475569;font-size:10pt">{dim.get("justificacion","")}</p>
</div>"""

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Madurez Digital</title></head><body>
<div class="header"><h1>Diagrama de Madurez Digital</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
<p style="color:#475569">Escala: 1 (Inicial) → 5 (Optimizado) · Azul = estado actual · Gris = objetivo</p>
{bars}
</body></html>"""

    def _html_mapa_asis(self, destinatario: str) -> str:
        sis_data = json.loads(self.data.get("sistemas_json") or "{}")
        sistemas  = sis_data.get("sistemas", [])
        integ     = sis_data.get("integraciones", [])

        cards = "".join(f"""<div class="card">
  <strong>{s.get("nombre","")}</strong> · <em>{s.get("tipo","")}</em><br>
  <small>Áreas: {", ".join(s.get("areas_que_lo_usan",[]))}</small>
  {"<br><span style='color:#dc2626'>⚠ Dependencia de persona: " + s["dependencia_persona"]["nombre"] + "</span>" if s.get("dependencia_persona") else ""}
  {"".join(f"<br>· {l}" for l in s.get("limitaciones_mencionadas",[])[:3])}
</div>""" for s in sistemas)

        int_rows = "".join(f"<tr><td>{i.get('de','')}</td><td>{i.get('hacia','')}</td><td>{i.get('tipo','')}</td><td>{i.get('riesgo','')}</td></tr>" for i in integ)

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Mapa As-Is</title></head><body>
<div class="header"><h1>Mapa de Sistemas As-Is</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
<h2>Sistemas detectados</h2>{cards}
{"<h2>Integraciones</h2><table><thead><tr><th>Desde</th><th>Hacia</th><th>Tipo</th><th>Riesgo</th></tr></thead><tbody>" + int_rows + "</tbody></table>" if integ else ""}
</body></html>"""

    def _html_estrategia(self, destinatario: str) -> str:
        gaps_data = json.loads(self.data.get("gaps_json") or "{}")
        preguntas_pendientes = [g for g in gaps_data.get("gaps_criticos", []) if g.get("urgencia") == "Alta"]

        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Estrategia de Diagnóstico</title></head><body>
<div class="header"><h1>Estrategia de Diagnóstico</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
<h2>Cobertura actual</h2>
<p>Áreas cubiertas: {", ".join(gaps_data.get("cobertura_actual",{}).get("areas_cubiertas",[]))}</p>
<p>Áreas pendientes: {", ".join(gaps_data.get("cobertura_actual",{}).get("areas_no_cubiertas",[]))}</p>
<h2>Próximas entrevistas recomendadas</h2>
{"".join(f'<div class="card"><strong>{e.get("area","")}</strong> · {e.get("duracion_estimada","60 min")}<br>Temas: {", ".join(e.get("temas_clave",[]))}</div>' for e in gaps_data.get("proximas_entrevistas_recomendadas",[]))}
<h2>Preguntas críticas pendientes</h2>
{"".join(f'<div class="card"><span class="badge badge-alta">Alta</span> {g.get("pregunta_sugerida","")}<br><small>{g.get("descripcion","")}</small></div>' for g in preguntas_pendientes)}
</body></html>"""

    def _html_generico(self, destinatario: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{self.nombre}</title></head><body>
<div class="header"><h1>Diagnóstico Empresarial</h1>
<div class="meta">{self.nombre} · {datetime.now().strftime("%d/%m/%Y")}</div></div>
<p>Artefacto generado por Transf-AI.</p>
</body></html>"""

    # ─── PPTX ─────────────────────────────────────────────────────────────

    def export_pptx(self, artefacto: str, destinatario: str) -> bytes:
        try:
            from pptx import Presentation
            from pptx.util import Inches, Pt, Emu
            from pptx.dml.color import RGBColor
            from pptx.enum.text import PP_ALIGN
        except ImportError:
            raise RuntimeError("python-pptx no instalado")

        prs = Presentation()
        prs.slide_width  = Inches(13.33)
        prs.slide_height = Inches(7.5)

        blank_layout = prs.slide_layouts[6]
        title_layout = prs.slide_layouts[5]

        def add_title_slide(title: str, subtitle: str):
            slide = prs.slides.add_slide(blank_layout)
            bg = slide.background.fill
            bg.solid()
            bg.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)

            tf = slide.shapes.add_textbox(Inches(1), Inches(2.5), Inches(11), Inches(1.5))
            p = tf.text_frame.paragraphs[0]
            p.text = title
            p.runs[0].font.size = Pt(36)
            p.runs[0].font.bold = True
            p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

            tf2 = slide.shapes.add_textbox(Inches(1), Inches(4), Inches(11), Inches(1))
            p2 = tf2.text_frame.paragraphs[0]
            p2.text = subtitle
            p2.runs[0].font.size = Pt(18)
            p2.runs[0].font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

        def add_content_slide(title: str, bullets: list[str]):
            slide = prs.slides.add_slide(blank_layout)
            tf_title = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12), Inches(0.8))
            p = tf_title.text_frame.paragraphs[0]
            p.text = title
            p.runs[0].font.size = Pt(22)
            p.runs[0].font.bold = True
            p.runs[0].font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

            # Línea azul debajo del título
            from pptx.util import Pt as Pt2
            line = slide.shapes.add_connector(1, Inches(0.5), Inches(1.15), Inches(12.83), Inches(1.15))
            line.line.color.rgb = RGBColor(0x3B, 0x82, 0xF6)
            line.line.width = Pt2(2)

            tf_body = slide.shapes.add_textbox(Inches(0.5), Inches(1.3), Inches(12), Inches(5.8))
            tf_body.text_frame.word_wrap = True
            for i, bullet in enumerate(bullets[:8]):
                if i == 0:
                    para = tf_body.text_frame.paragraphs[0]
                else:
                    para = tf_body.text_frame.add_paragraph()
                para.text = f"• {bullet}"
                para.runs[0].font.size = Pt(14)
                para.space_before = Pt(6)

        # Portada
        add_title_slide(f"Diagnóstico de Transformación Digital", self.nombre)

        orch = json.loads(self.data.get("orquestador_json") or "{}")
        diag = orch.get("diagnostico_ejecutivo", {})

        if artefacto in ("informe_ejecutivo", "estrategia_diagnostico"):
            if diag.get("situacion_actual"):
                add_content_slide("Situación actual", [diag["situacion_actual"]])
            if diag.get("patrones_detectados"):
                add_content_slide("Patrones detectados", [diag["patrones_detectados"]])

            dolores_data = json.loads(self.data.get("dolores_json") or "{}")
            altos = [d for d in dolores_data.get("dolores", []) if d.get("severidad") == "Alta"]
            if altos:
                add_content_slide("Hallazgos críticos", [d["descripcion"] for d in altos[:6]])

            ini_data = json.loads(self.data.get("iniciativas_json") or "{}")
            qw = [i for i in ini_data.get("iniciativas", []) if i.get("es_quick_win")]
            if qw:
                add_content_slide("Quick Wins", [f"{i['nombre']} — {i.get('esfuerzo_estimado','')}" for i in qw[:5]])

            if diag.get("proximos_pasos"):
                add_content_slide("Próximos pasos", [diag["proximos_pasos"]])

        elif artefacto == "matriz_stakeholders":
            sh_data = json.loads(self.data.get("stakeholders_json") or "{}")
            for sh in sh_data.get("stakeholders", []):
                add_content_slide(
                    sh.get("nombre", ""),
                    [
                        f"Rol: {sh.get('rol_declarado','')}",
                        f"Disposición al cambio: {sh.get('disposicion_al_cambio','')}",
                        f"Recomendación: {sh.get('recomendacion_change_mgmt','')}",
                    ] + sh.get("señales_detectadas", [])[:3]
                )

        elif artefacto == "diagrama_madurez":
            madurez = json.loads(self.data.get("madurez_json") or "[]")
            if isinstance(madurez, dict):
                madurez = madurez.get("dimensiones", [])
            bullets = [f"{d.get('nombre','')}: {d.get('nivel_actual',1)}/5 → objetivo {d.get('nivel_objetivo',5)}/5" for d in madurez]
            add_content_slide("Diagnóstico de Madurez Digital", bullets)

        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            prs.save(f.name)
            return Path(f.name).read_bytes()

    # ─── DOCX ─────────────────────────────────────────────────────────────

    def export_docx(self, artefacto: str, destinatario: str) -> bytes:
        try:
            from docx import Document
            from docx.shared import Pt, RGBColor, Inches
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            raise RuntimeError("python-docx no instalado")

        doc = Document()

        # Estilos
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        # Portada
        h = doc.add_heading(f"Diagnóstico de Transformación Digital", 0)
        h.runs[0].font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        doc.add_paragraph(f"{self.nombre} · {datetime.now().strftime('%d/%m/%Y')}")
        doc.add_page_break()

        orch = json.loads(self.data.get("orquestador_json") or "{}")
        diag = orch.get("diagnostico_ejecutivo", {})

        if diag.get("situacion_actual"):
            doc.add_heading("Situación actual", 1)
            doc.add_paragraph(diag["situacion_actual"])

        if diag.get("patrones_detectados"):
            doc.add_heading("Patrones detectados", 1)
            doc.add_paragraph(diag["patrones_detectados"])

        dolores_data = json.loads(self.data.get("dolores_json") or "{}")
        altos = [d for d in dolores_data.get("dolores", []) if d.get("severidad") == "Alta"]
        if altos:
            doc.add_heading("Hallazgos críticos", 1)
            for d in altos:
                p = doc.add_paragraph(style="List Bullet")
                p.add_run(d["descripcion"]).bold = True
                if d.get("cita_textual"):
                    doc.add_paragraph(f'"{d["cita_textual"]}"', style="Quote")

        ini_data = json.loads(self.data.get("iniciativas_json") or "{}")
        iniciativas = ini_data.get("iniciativas", [])
        if iniciativas:
            doc.add_heading("Iniciativas recomendadas", 1)
            for i in iniciativas:
                doc.add_heading(i.get("nombre", ""), 2)
                doc.add_paragraph(i.get("descripcion_ejecutiva", ""))
                p = doc.add_paragraph()
                p.add_run(f"Tipo: {i.get('tipo_solucion','')} · Esfuerzo: {i.get('esfuerzo_estimado','—')} · Quick win: {'Sí' if i.get('es_quick_win') else 'No'}")

        if diag.get("proximos_pasos"):
            doc.add_heading("Próximos pasos", 1)
            doc.add_paragraph(diag["proximos_pasos"])

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            doc.save(f.name)
            return Path(f.name).read_bytes()
