"""
MyPDF Studio - Motor de OCR (Reconhecimento Óptico de Caracteres) Offline
Suporta RapidOCR (ONNX Runtime nativo 100% offline sem instalações externas)
e fallback para Pytesseract.
Permite:
1. Extrair texto de páginas escaneadas ou imagens (.png, .jpg)
2. Converter um PDF escaneado em PDF Pesquisável/Selecionável (camada de texto sobre a imagem)
"""

from __future__ import annotations
import os
from typing import List, Tuple, Optional, Callable
import fitz  # PyMuPDF


class OCREngine:
    _instance = None

    def __init__(self):
        self._rapid_ocr = None
        self._init_error: Optional[str] = None

    @classmethod
    def get_instance(cls) -> "OCREngine":
        if cls._instance is None:
            cls._instance = OCREngine()
        return cls._instance

    def _ensure_engine(self):
        if self._rapid_ocr is not None:
            return
        try:
            from rapidocr_onnxruntime import RapidOCR
            self._rapid_ocr = RapidOCR()
        except Exception as e:
            self._init_error = str(e)
            raise RuntimeError(f"Não foi possível inicializar o motor de OCR: {e}")

    def ocr_image_bytes(
        self, png_bytes: bytes
    ) -> List[Tuple[Tuple[float, float, float, float], str, float]]:
        """
        Executa OCR em uma imagem PNG em bytes.
        Retorna lista de ((x0, y0, x1, y1), texto, confianca).
        """
        self._ensure_engine()
        result, _ = self._rapid_ocr(png_bytes)
        items: List[Tuple[Tuple[float, float, float, float], str, float]] = []
        if not result:
            return items
        for entry in result:
            # entry = [ [[x0,y0],[x1,y0],[x1,y1],[x0,y1]], text, score ]
            box, text, score = entry[0], str(entry[1]), float(entry[2])
            xs = [pt[0] for pt in box]
            ys = [pt[1] for pt in box]
            rect = (min(xs), min(ys), max(xs), max(ys))
            if text.strip():
                items.append((rect, text.strip(), score))
        # Ordena de cima para baixo, esquerda para direita
        items.sort(key=lambda it: (round(it[0][1] / 12.0), it[0][0]))
        return items

    def ocr_pdf_page(
        self, doc: fitz.Document, page_index: int, dpi_zoom: float = 2.0
    ) -> Tuple[str, List[Tuple[Tuple[float, float, float, float], str]]]:
        """
        Executa OCR em uma página de um fitz.Document.
        Retorna (texto_completo_da_pagina, lista_de_(rect_em_coordenadas_pdf, texto)).
        """
        page = doc[page_index]
        mat = fitz.Matrix(dpi_zoom, dpi_zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        png_bytes = pix.tobytes("png")

        raw_items = self.ocr_image_bytes(png_bytes)
        pdf_boxes: List[Tuple[Tuple[float, float, float, float], str]] = []
        lines_text: List[str] = []

        for (x0, y0, x1, y1), txt, _score in raw_items:
            pdf_rect = (
                x0 / dpi_zoom,
                y0 / dpi_zoom,
                x1 / dpi_zoom,
                y1 / dpi_zoom,
            )
            pdf_boxes.append((pdf_rect, txt))
            lines_text.append(txt)

        return "\n".join(lines_text), pdf_boxes

    def make_page_searchable(
        self, doc: fitz.Document, page_index: int, dpi_zoom: float = 2.0
    ) -> str:
        """
        Roda OCR na página e injeta camada invisível de texto selecionável (render_mode=3)
        exatamente sobre as palavras da imagem escaneada, permitindo Ctrl+C e Ctrl+F!
        """
        page = doc[page_index]
        full_text, pdf_boxes = self.ocr_pdf_page(doc, page_index, dpi_zoom=dpi_zoom)
        for (x0, y0, x1, y1), txt in pdf_boxes:
            box_h = max(6.0, (y1 - y0) * 0.82)
            page.insert_text(
                fitz.Point(x0, y1 - 1.5),
                txt,
                fontsize=box_h,
                fontname="helv",
                render_mode=3,  # Texto invisível, porém 100% selecionável com o mouse e pesquisável!
            )
        return full_text

    def make_document_searchable(
        self,
        doc: fitz.Document,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> str:
        """
        Aplica OCR em todas as páginas escaneadas do documento (ou em todas as páginas)
        e retorna todo o texto extraído.
        """
        total = len(doc)
        all_texts: List[str] = []
        for idx in range(total):
            if progress_callback:
                progress_callback(idx + 1, total)
            existing = doc[idx].get_text("text").strip()
            if len(existing) > 30:
                all_texts.append(f"--- Página {idx + 1} ---\n{existing}")
            else:
                ocr_txt = self.make_page_searchable(doc, idx)
                all_texts.append(f"--- Página {idx + 1} (OCR) ---\n{ocr_txt}")
        return "\n\n".join(all_texts)
