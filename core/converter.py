"""
MyPDF Studio - Central Completa de Conversões de Mercado
Suporta conversões bidirecionais (De / Para):
- PDF <-> Word (.docx)
- PDF <-> Excel (.xlsx, .csv)
- PDF <-> PowerPoint (.pptx)
- PDF <-> Imagens (.png, .jpg, .webp, .tiff, .bmp)
- PDF <-> Texto (.txt), HTML (.html) e Markdown (.md)
Inclui integração nativa com Microsoft Office (COM) quando instalado e motores
independentes 100% Python/C (pdf2docx, PyMuPDF Story, openpyxl, python-pptx, Pillow, OCR)
para funcionar em qualquer computador Windows sem dependências externas.
"""

from __future__ import annotations
import os
import io
import csv
import html
import tempfile
from typing import List, Optional, Callable
import fitz  # PyMuPDF
from PIL import Image


class DocumentConverter:
    """Realiza conversões entre PDF e os principais formatos de mercado."""

    # ==================================================================
    # 1. PDF -> WORD (.docx)
    # ==================================================================
    @staticmethod
    def pdf_to_word(
        pdf_path: str,
        docx_path: str,
        use_ocr_if_scanned: bool = True,
        progress_cb: Optional[Callable[[int, int], None]] = None,
    ) -> str:
        pdf_path = os.path.abspath(pdf_path)
        docx_path = os.path.abspath(docx_path)

        # Verifica se o PDF é escaneado (sem texto selecionável)
        doc = fitz.open(pdf_path)
        total_chars = sum(len(page.get_text("text").strip()) for page in doc)
        num_pages = len(doc)

        # Se for escaneado e OCR estiver ativo, cria versão com texto + imagem no Word
        if total_chars < 20 and use_ocr_if_scanned:
            try:
                from docx import Document
                from docx.shared import Inches, Pt
                from core.ocr_engine import OCREngine

                ocr = OCREngine.get_instance()
                word_doc = Document()
                for idx, page in enumerate(doc):
                    if progress_cb:
                        progress_cb(idx + 1, num_pages)
                    ocr_text, _ = ocr.ocr_pdf_page(doc, idx, dpi_zoom=2.0)
                    # Insere também a imagem da página caso haja assinaturas/carimbos
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                    img_stream = io.BytesIO(pix.tobytes("png"))
                    word_doc.add_picture(img_stream, width=Inches(6.0))
                    if ocr_text.strip():
                        p = word_doc.add_paragraph()
                        run = p.add_run(ocr_text)
                        run.font.size = Pt(10.5)
                    if idx < num_pages - 1:
                        word_doc.add_page_break()
                doc.close()
                word_doc.save(docx_path)
                return docx_path
            except Exception:
                pass
        doc.close()

        # Conversão estruturada de alta fidelidade via pdf2docx
        try:
            from pdf2docx import Converter

            cv = Converter(pdf_path)
            cv.convert(docx_path, start=0, end=None)
            cv.close()
            if os.path.exists(docx_path) and os.path.getsize(docx_path) > 0:
                return docx_path
        except Exception:
            pass

        # Fallback: construção direta com python-docx
        from docx import Document
        from docx.shared import Pt, Inches

        doc = fitz.open(pdf_path)
        word_doc = Document()
        for idx, page in enumerate(doc):
            if progress_cb:
                progress_cb(idx + 1, len(doc))
            text = page.get_text("text").strip()
            if text:
                for para in text.split("\n\n"):
                    clean_p = para.strip()
                    if clean_p:
                        p = word_doc.add_paragraph(clean_p)
                        for r in p.runs:
                            r.font.size = Pt(11)
            else:
                pix = page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
                word_doc.add_picture(io.BytesIO(pix.tobytes("png")), width=Inches(6.2))
            if idx < len(doc) - 1:
                word_doc.add_page_break()
        doc.close()
        word_doc.save(docx_path)
        return docx_path

    # ==================================================================
    # 2. WORD (.docx, .doc, .rtf) -> PDF
    # ==================================================================
    @staticmethod
    def word_to_pdf(docx_path: str, pdf_path: str) -> str:
        docx_path = os.path.abspath(docx_path)
        pdf_path = os.path.abspath(pdf_path)

        # Tentativa 1: Automação nativa do Microsoft Word (fidelidade 100%)
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            try:
                wdoc = word.Documents.Open(docx_path, ReadOnly=True)
                wdoc.SaveAs(pdf_path, FileFormat=17)  # 17 = wdFormatPDF
                wdoc.Close(False)
                word.Quit()
                if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
                    return pdf_path
            except Exception:
                try:
                    word.Quit()
                except Exception:
                    pass
        except Exception:
            pass

        # Tentativa 2: Renderizador Nativo Independente (python-docx + PyMuPDF Story HTML)
        from docx import Document

        wdoc = Document(docx_path)
        html_parts = [
            "<html><head><style>",
            "body { font-family: sans-serif; font-size: 11pt; line-height: 1.45; color: #111111; }",
            "h1 { font-size: 18pt; color: #1a365d; margin-top: 12pt; margin-bottom: 6pt; }",
            "h2 { font-size: 15pt; color: #2b6cb0; margin-top: 10pt; margin-bottom: 5pt; }",
            "h3 { font-size: 13pt; color: #2d3748; margin-top: 8pt; margin-bottom: 4pt; }",
            "p { margin-top: 0pt; margin-bottom: 7pt; }",
            "table { border-collapse: collapse; width: 100%; margin-top: 8pt; margin-bottom: 8pt; }",
            "td, th { border: 1px solid #888888; padding: 5pt; font-size: 10pt; }",
            "</style></head><body>",
        ]

        for para in wdoc.paragraphs:
            style_name = (para.style.name if para.style else "").lower()
            tag = "p"
            if "heading 1" in style_name or "título 1" in style_name:
                tag = "h1"
            elif "heading 2" in style_name or "título 2" in style_name:
                tag = "h2"
            elif "heading 3" in style_name or "título 3" in style_name:
                tag = "h3"

            runs_html = []
            for r in para.runs:
                t = html.escape(r.text).replace("\n", "<br/>")
                if not t:
                    continue
                if r.bold:
                    t = f"<b>{t}</b>"
                if r.italic:
                    t = f"<i>{t}</i>"
                if r.underline:
                    t = f"<u>{t}</u>"
                runs_html.append(t)

            inner = "".join(runs_html) if runs_html else html.escape(para.text)
            if inner.strip():
                html_parts.append(f"<{tag}>{inner}</{tag}>")

        for tbl in wdoc.tables:
            html_parts.append("<table>")
            for r_idx, row in enumerate(tbl.rows):
                html_parts.append("<tr>")
                cell_tag = "th" if r_idx == 0 else "td"
                for cell in row.cells:
                    cell_txt = html.escape(cell.text.strip()).replace("\n", "<br/>")
                    html_parts.append(f"<{cell_tag}>{cell_txt}</{cell_tag}>")
                html_parts.append("</tr>")
            html_parts.append("</table>")

        html_parts.append("</body></html>")
        full_html = "\n".join(html_parts)
        DocumentConverter._render_html_to_pdf(full_html, pdf_path)
        return pdf_path

    # ==================================================================
    # 3. PDF -> EXCEL (.xlsx / .csv)
    # ==================================================================
    @staticmethod
    def pdf_to_excel(pdf_path: str, output_path: str) -> str:
        pdf_path = os.path.abspath(pdf_path)
        output_path = os.path.abspath(output_path)
        is_csv = output_path.lower().endswith(".csv")

        doc = fitz.open(pdf_path)
        all_rows_for_csv: List[List[str]] = []

        if not is_csv:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment

            wb = openpyxl.Workbook()
            # Remove sheet padrão depois de criar as reais
            default_ws = wb.active
            sheets_created = 0

        for p_idx, page in enumerate(doc):
            page_rows: List[List[str]] = []
            # Tenta detector nativo de tabelas do PyMuPDF
            try:
                tabs = page.find_tables()
                if tabs and tabs.tables:
                    for t in tabs.tables:
                        extracted = t.extract()
                        for r in extracted:
                            cleaned = [str(c).replace("\n", " ").strip() if c is not None else "" for c in r]
                            if any(cleaned):
                                page_rows.append(cleaned)
                        page_rows.append([])
            except Exception:
                pass

            # Se não encontrou grade formal, organiza linhas e colunas por coordenadas (Y, X)
            if not page_rows:
                words = page.get_text("words")
                if words:
                    # Agrupa palavras em linhas com tolerância vertical de 4 pontos
                    words_sorted = sorted(words, key=lambda w: (round(w[1] / 5.0), w[0]))
                    lines_dict = {}
                    for w in words_sorted:
                        line_key = round(w[1] / 5.0)
                        lines_dict.setdefault(line_key, []).append(w)

                    for _, line_words in sorted(lines_dict.items()):
                        line_words.sort(key=lambda w: w[0])
                        # Separa em colunas quando a distância horizontal entre palavras > 18pt
                        cols: List[str] = []
                        curr_col: List[str] = []
                        last_x1 = None
                        for w in line_words:
                            if last_x1 is not None and (w[0] - last_x1) > 18.0:
                                cols.append(" ".join(curr_col))
                                curr_col = [w[4]]
                            else:
                                curr_col.append(w[4])
                            last_x1 = w[2]
                        if curr_col:
                            cols.append(" ".join(curr_col))
                        if any(cols):
                            page_rows.append(cols)

            if is_csv:
                if page_rows:
                    all_rows_for_csv.append([f"=== Página {p_idx + 1} ==="])
                    all_rows_for_csv.extend(page_rows)
            else:
                ws = wb.create_sheet(title=f"Pagina_{p_idx + 1}")
                sheets_created += 1
                header_font = Font(bold=True, color="FFFFFF")
                header_fill = PatternFill("solid", fgColor="1E3A8A")
                for r_i, row_vals in enumerate(page_rows, start=1):
                    ws.append(row_vals)
                    if r_i == 1 and len(row_vals) > 1:
                        for c_i in range(1, len(row_vals) + 1):
                            cell = ws.cell(row=1, column=c_i)
                            cell.font = header_font
                            cell.fill = header_fill
                            cell.alignment = Alignment(vertical="center")

                # Ajusta largura das colunas
                for col in ws.columns:
                    max_l = max((len(str(cell.value or "")) for cell in col), default=10)
                    col_letter = col[0].column_letter
                    ws.column_dimensions[col_letter].width = min(max(max_l + 3, 12), 55)

        doc.close()

        if is_csv:
            with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerows(all_rows_for_csv)
        else:
            if sheets_created > 0 and default_ws in wb.worksheets:
                wb.remove(default_ws)
            wb.save(output_path)

        return output_path

    # ==================================================================
    # 4. EXCEL (.xlsx / .csv) -> PDF
    # ==================================================================
    @staticmethod
    def excel_to_pdf(excel_path: str, pdf_path: str) -> str:
        excel_path = os.path.abspath(excel_path)
        pdf_path = os.path.abspath(pdf_path)

        # Tentativa 1: Automação Microsoft Excel COM se instalado
        if not excel_path.lower().endswith(".csv"):
            try:
                import pythoncom
                import win32com.client

                pythoncom.CoInitialize()
                excel = win32com.client.DispatchEx("Excel.Application")
                excel.Visible = False
                excel.DisplayAlerts = False
                try:
                    wb = excel.Workbooks.Open(excel_path, ReadOnly=True)
                    wb.ExportAsFixedFormat(0, pdf_path)  # 0 = xlTypePDF
                    wb.Close(False)
                    excel.Quit()
                    if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
                        return pdf_path
                except Exception:
                    try:
                        excel.Quit()
                    except Exception:
                        pass
            except Exception:
                pass

        # Tentativa 2: Renderização tabular nativa para PDF (Paisagem A4)
        html_parts = [
            "<html><head><style>",
            "body { font-family: sans-serif; font-size: 9pt; }",
            "h2 { color: #1e3a8a; font-size: 13pt; margin-bottom: 6pt; }",
            "table { border-collapse: collapse; width: 100%; margin-bottom: 14pt; }",
            "th { background-color: #1e3a8a; color: #ffffff; font-weight: bold; border: 1px solid #666666; padding: 4pt; }",
            "td { border: 1px solid #999999; padding: 4pt; }",
            "</style></head><body>",
        ]

        if excel_path.lower().endswith(".csv"):
            html_parts.append(f"<h2>{html.escape(os.path.basename(excel_path))}</h2><table>")
            with open(excel_path, "r", encoding="utf-8-sig", errors="replace") as f:
                sample = f.read(2048)
                f.seek(0)
                delim = ";" if sample.count(";") >= sample.count(",") else ","
                reader = csv.reader(f, delimiter=delim)
                for r_idx, row in enumerate(reader):
                    if not any(row):
                        continue
                    tag = "th" if r_idx == 0 else "td"
                    html_parts.append("<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in row) + "</tr>")
            html_parts.append("</table>")
        else:
            import openpyxl

            wb = openpyxl.load_workbook(excel_path, data_only=True)
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                html_parts.append(f"<h2>Planilha: {html.escape(sheet_name)}</h2><table>")
                for r_idx, row in enumerate(ws.iter_rows(values_only=True)):
                    if not any(v is not None and str(v).strip() != "" for v in row):
                        continue
                    tag = "th" if r_idx == 0 else "td"
                    cells = "".join(
                        f"<{tag}>{html.escape(str(v) if v is not None else '')}</{tag}>"
                        for v in row
                    )
                    html_parts.append(f"<tr>{cells}</tr>")
                html_parts.append("</table>")
            wb.close()

        html_parts.append("</body></html>")
        DocumentConverter._render_html_to_pdf("\n".join(html_parts), pdf_path, landscape=True)
        return pdf_path

    # ==================================================================
    # 5. PDF <-> POWERPOINT (.pptx)
    # ==================================================================
    @staticmethod
    def pdf_to_pptx(pdf_path: str, pptx_path: str, dpi_zoom: float = 2.0) -> str:
        from pptx import Presentation
        from pptx.util import Inches

        doc = fitz.open(pdf_path)
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        blank_layout = prs.slide_layouts[6]

        for page in doc:
            slide = prs.slides.add_slide(blank_layout)
            pix = page.get_pixmap(matrix=fitz.Matrix(dpi_zoom, dpi_zoom), alpha=False)
            img_bytes = io.BytesIO(pix.tobytes("png"))

            # Centraliza mantendo proporção no slide
            page_ratio = pix.width / max(1, pix.height)
            slide_w = 13.333
            slide_h = 7.5
            if page_ratio > (slide_w / slide_h):
                w_in = slide_w
                h_in = slide_w / page_ratio
            else:
                h_in = slide_h
                w_in = slide_h * page_ratio
            left = (slide_w - w_in) / 2.0
            top = (slide_h - h_in) / 2.0
            slide.shapes.add_picture(
                img_bytes, Inches(left), Inches(top), width=Inches(w_in), height=Inches(h_in)
            )

        doc.close()
        prs.save(pptx_path)
        return pptx_path

    @staticmethod
    def pptx_to_pdf(pptx_path: str, pdf_path: str) -> str:
        pptx_path = os.path.abspath(pptx_path)
        pdf_path = os.path.abspath(pdf_path)

        # Tentativa 1: Automação PowerPoint COM se disponível
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            ppt = win32com.client.DispatchEx("PowerPoint.Application")
            try:
                pres = ppt.Presentations.Open(pptx_path, ReadOnly=1, WithWindow=0)
                pres.SaveAs(pdf_path, 32)  # 32 = ppSaveAsPDF
                pres.Close()
                ppt.Quit()
                if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
                    return pdf_path
            except Exception:
                try:
                    ppt.Quit()
                except Exception:
                    pass
        except Exception:
            pass

        # Tentativa 2: Renderização nativa via python-pptx + PyMuPDF
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        prs = Presentation(pptx_path)
        pdf_doc = fitz.open()
        slide_w_emu = prs.slide_width or 9144000
        slide_h_emu = prs.slide_height or 6858000
        pdf_w = 842.0
        pdf_h = pdf_w * (slide_h_emu / slide_w_emu)

        for s_idx, slide in enumerate(prs.slides):
            page = pdf_doc.new_page(width=pdf_w, height=pdf_h)
            scale_x = pdf_w / slide_w_emu
            scale_y = pdf_h / slide_h_emu

            for shape in slide.shapes:
                x0 = (shape.left or 0) * scale_x
                y0 = (shape.top or 0) * scale_y
                w = (shape.width or 0) * scale_x
                h = (shape.height or 0) * scale_y
                rect = fitz.Rect(x0, y0, x0 + w, y0 + h)

                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    try:
                        page.insert_image(rect, stream=shape.image.blob, keep_proportion=True)
                    except Exception:
                        pass
                elif shape.has_text_frame:
                    text = shape.text_frame.text.strip()
                    if text:
                        page.insert_textbox(
                            rect,
                            text,
                            fontsize=14,
                            fontname="helv",
                            color=(0.1, 0.1, 0.1),
                        )

        pdf_doc.save(pdf_path, garbage=3, deflate=True)
        pdf_doc.close()
        return pdf_path

    # ==================================================================
    # 6. PDF <-> IMAGENS (.png, .jpg, .webp, .tiff, .bmp)
    # ==================================================================
    @staticmethod
    def pdf_to_images(
        pdf_path: str, output_dir: str, fmt: str = "png", dpi: int = 200
    ) -> List[str]:
        os.makedirs(output_dir, exist_ok=True)
        doc = fitz.open(pdf_path)
        base = os.path.splitext(os.path.basename(pdf_path))[0]
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        ext = fmt.lower().lstrip(".")
        saved_files: List[str] = []

        for idx, page in enumerate(doc):
            pix = page.get_pixmap(matrix=mat, alpha=False)
            out_file = os.path.join(output_dir, f"{base}_pag_{idx + 1:03d}.{ext}")
            if ext in ("png", "jpg", "jpeg"):
                pix.save(out_file)
            else:
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                img.save(out_file)
            saved_files.append(out_file)

        doc.close()
        return saved_files

    @staticmethod
    def images_to_pdf(
        image_paths: List[str], output_pdf_path: str, fit_a4: bool = True
    ) -> str:
        pdf_doc = fitz.open()
        for img_path in image_paths:
            with Image.open(img_path) as im:
                rgb_im = im.convert("RGB")
                buf = io.BytesIO()
                rgb_im.save(buf, format="JPEG", quality=92)
                img_bytes = buf.getvalue()
                iw, ih = rgb_im.size

            if fit_a4:
                # A4 retrato ou paisagem conforme orientação da imagem
                if iw > ih:
                    pw, ph = 842.0, 595.0
                else:
                    pw, ph = 595.0, 842.0
                page = pdf_doc.new_page(width=pw, height=ph)
                margin = 18.0
                target_rect = fitz.Rect(margin, margin, pw - margin, ph - margin)
                page.insert_image(target_rect, stream=img_bytes, keep_proportion=True)
            else:
                page = pdf_doc.new_page(width=float(iw), height=float(ih))
                page.insert_image(fitz.Rect(0, 0, float(iw), float(ih)), stream=img_bytes)

        pdf_doc.save(output_pdf_path, garbage=3, deflate=True)
        pdf_doc.close()
        return output_pdf_path

    # ==================================================================
    # 7. PDF <-> TEXTO (.txt), HTML (.html) e MARKDOWN (.md)
    # ==================================================================
    @staticmethod
    def pdf_to_text_format(pdf_path: str, output_path: str, fmt: str = "txt") -> str:
        fmt = fmt.lower().lstrip(".")
        if fmt == "md":
            try:
                import pymupdf4llm

                md_text = pymupdf4llm.to_markdown(pdf_path)
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(md_text)
                return output_path
            except Exception:
                pass

        doc = fitz.open(pdf_path)
        if fmt == "html":
            parts = [
                "<!DOCTYPE html><html><head><meta charset='utf-8'>",
                f"<title>{html.escape(os.path.basename(pdf_path))}</title>",
                "<style>body{background:#f1f5f9;font-family:sans-serif;padding:20px;}",
                ".page{background:white;max-width:820px;margin:20px auto;padding:32px;box-shadow:0 2px 8px rgba(0,0,0,0.12);}</style>",
                "</head><body>",
            ]
            for page in doc:
                parts.append(f"<div class='page'>{page.get_text('html')}</div>")
            parts.append("</body></html>")
            content = "\n".join(parts)
        else:
            pages_txt = []
            for idx, page in enumerate(doc):
                t = page.get_text("text").strip()
                pages_txt.append(f"--- Página {idx + 1} ---\n{t}")
            content = "\n\n".join(pages_txt)

        doc.close()
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        return output_path

    @staticmethod
    def text_or_html_or_md_to_pdf(input_path: str, output_pdf_path: str) -> str:
        ext = os.path.splitext(input_path)[1].lower()
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()

        if ext in (".html", ".htm"):
            html_str = raw
        elif ext in (".md", ".markdown"):
            try:
                import markdown

                body = markdown.markdown(raw, extensions=["tables", "fenced_code"])
            except Exception:
                body = "<pre>" + html.escape(raw) + "</pre>"
            html_str = (
                "<html><head><style>"
                "body { font-family: sans-serif; font-size: 11pt; line-height: 1.45; }"
                "table { border-collapse: collapse; width: 100%; }"
                "td, th { border: 1px solid #777; padding: 5pt; }"
                "</style></head><body>" + body + "</body></html>"
            )
        else:
            escaped = html.escape(raw).replace("\n", "<br/>")
            html_str = (
                "<html><head><style>"
                "body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.4; }"
                "</style></head><body><p>" + escaped + "</p></body></html>"
            )

        DocumentConverter._render_html_to_pdf(html_str, output_pdf_path)
        return output_pdf_path

    # ==================================================================
    # Helper Interno: Renderiza HTML multipágina em PDF com fitz.Story
    # ==================================================================
    @staticmethod
    def _render_html_to_pdf(html_content: str, output_pdf_path: str, landscape: bool = False):
        mediabox = fitz.Rect(0, 0, 842, 595) if landscape else fitz.Rect(0, 0, 595, 842)
        where = mediabox + (36, 36, -36, -36)
        story = fitz.Story(html=html_content)
        writer = fitz.DocumentWriter(output_pdf_path)
        more = 1
        while more:
            device = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(device)
            writer.end_page()
        writer.close()
