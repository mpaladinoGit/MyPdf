"""
MyPDF Studio - Motor Principal de PDF (PyMuPDF / MuPDF)
Suporta leitura HD, seleção de texto por coordenadas, busca, edição de texto existente,
anotações, marca-texto, tarja preta, assinatura/imagem, marca d'água, numeração,
organização de páginas (Merge, Split, Girar, Excluir, Reordenar), compressão, senha e Undo/Redo.
"""

from __future__ import annotations
import os
import io
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any
import fitz  # PyMuPDF

# Configura nível máximo de Anti-Aliasing (8 bits) e nitidez de linhas vetoriais no motor MuPDF
try:
    _fitz_tools = fitz.Tools()
    _fitz_tools.set_aa_level(8)
    _fitz_tools.set_graphics_min_line_width(0.25)
except Exception:
    pass


@dataclass
class TextBlockInfo:
    """Representa um bloco ou linha de texto existente na página para edição direta."""
    page_index: int
    rect: Tuple[float, float, float, float]  # (x0, y0, x1, y1) em coordenadas do PDF
    text: str
    font_size: float = 11.0
    font_name: str = "helv"
    color_rgb: Tuple[int, int, int] = (0, 0, 0)


@dataclass
class SearchMatch:
    """Representa uma ocorrência encontrada na busca (Ctrl+F)."""
    page_index: int
    rect: Tuple[float, float, float, float]
    snippet: str


class PDFDocumentEngine:
    """Gerencia um documento PDF aberto com suporte a Undo/Redo em memória."""

    MAX_UNDO_STEPS = 15

    def __init__(self, file_path: Optional[str] = None):
        self.file_path: Optional[str] = None
        self.doc: Optional[fitz.Document] = None
        self.is_modified: bool = False
        self._undo_stack: List[bytes] = []
        self._redo_stack: List[bytes] = []
        if file_path:
            self.open(file_path)

    # ------------------------------------------------------------------
    # Ciclo de Vida e Undo/Redo
    # ------------------------------------------------------------------
    def open(self, file_path: str, password: Optional[str] = None) -> bool:
        """Abre um arquivo PDF. Retorna False se precisar de senha inválida."""
        doc = fitz.open(file_path)
        if doc.needs_pass:
            if not password or not doc.authenticate(password):
                doc.close()
                raise PermissionError("PDF protegido por senha.")
        if self.doc:
            self.doc.close()
        self.doc = doc
        self.file_path = os.path.abspath(file_path)
        self.is_modified = False
        self._undo_stack.clear()
        self._redo_stack.clear()
        return True

    def create_blank(self, num_pages: int = 1, width: float = 595.0, height: float = 842.0):
        """Cria um novo PDF em branco (padrão A4)."""
        if self.doc:
            self.doc.close()
        self.doc = fitz.open()
        for _ in range(max(1, num_pages)):
            self.doc.new_page(width=width, height=height)
        self.file_path = None
        self.is_modified = True
        self._undo_stack.clear()
        self._redo_stack.clear()

    def close(self):
        if self.doc:
            self.doc.close()
            self.doc = None
        self._undo_stack.clear()
        self._redo_stack.clear()

    @property
    def page_count(self) -> int:
        return len(self.doc) if self.doc else 0

    def _push_undo(self):
        """Salva estado atual na pilha de Undo antes de qualquer modificação."""
        if not self.doc:
            return
        try:
            snapshot = self.doc.tobytes(garbage=0, deflate=False)
            self._undo_stack.append(snapshot)
            if len(self._undo_stack) > self.MAX_UNDO_STEPS:
                self._undo_stack.pop(0)
            self._redo_stack.clear()
        except Exception:
            pass

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self) -> bool:
        if not self.doc or not self._undo_stack:
            return False
        current_bytes = self.doc.tobytes(garbage=0, deflate=False)
        self._redo_stack.append(current_bytes)
        prev_bytes = self._undo_stack.pop()
        self.doc.close()
        self.doc = fitz.open("pdf", prev_bytes)
        self.is_modified = True
        return True

    def redo(self) -> bool:
        if not self.doc or not self._redo_stack:
            return False
        current_bytes = self.doc.tobytes(garbage=0, deflate=False)
        self._undo_stack.append(current_bytes)
        next_bytes = self._redo_stack.pop()
        self.doc.close()
        self.doc = fitz.open("pdf", next_bytes)
        self.is_modified = True
        return True

    def save(self, target_path: Optional[str] = None) -> str:
        """Salva o PDF no caminho especificado ou sobrescreve o original."""
        if not self.doc:
            raise RuntimeError("Nenhum documento aberto.")
        out_path = os.path.abspath(target_path or self.file_path or "")
        if not out_path:
            raise ValueError("Caminho de salvamento não informado.")

        # Se for salvar no mesmo arquivo aberto, grava em buffer/temp e substitui com segurança
        data = self.doc.tobytes(garbage=3, deflate=True)
        with open(out_path, "wb") as f:
            f.write(data)
        self.file_path = out_path
        self.is_modified = False
        return out_path

    # ------------------------------------------------------------------
    # Renderização de Página e Miniaturas
    # ------------------------------------------------------------------
    def get_page_size(self, page_index: int) -> Tuple[float, float]:
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return (595.0, 842.0)
        r = self.doc[page_index].rect
        return (r.width, r.height)

    def render_page_raw_rgb(
        self,
        page_index: int,
        zoom: float = 1.5,
        supersample: float = 2.5,
    ) -> Tuple[bytes, int, int, int, int, int]:
        """
        Renderiza a página com Supersampling (Ultra HD / Retina) direto em buffer RGB888 sem perdas.
        Retorna (rgb_samples, pix_w, pix_h, stride, logical_w, logical_h).
        """
        if not self.doc or not (0 <= page_index < len(self.doc)):
            raise IndexError("Índice de página inválido.")
        page = self.doc[page_index]
        logical_w = max(1, int(round(page.rect.width * zoom)))
        logical_h = max(1, int(round(page.rect.height * zoom)))

        effective_scale = zoom * max(1.0, supersample)
        mat = fitz.Matrix(effective_scale, effective_scale)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False, annots=True)
        return bytes(pix.samples), pix.width, pix.height, pix.stride, logical_w, logical_h

    def render_page_png_bytes(
        self,
        page_index: int,
        zoom: float = 1.5,
        highlight_rects: Optional[List[Tuple[float, float, float, float]]] = None,
    ) -> Tuple[bytes, int, int]:
        """Renderiza a página como PNG em bytes e retorna (png_bytes, width, height)."""
        if not self.doc or not (0 <= page_index < len(self.doc)):
            raise IndexError("Índice de página inválido.")
        page = self.doc[page_index]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False, annots=True)
        return pix.tobytes("png"), pix.width, pix.height

    def render_thumbnail_png(self, page_index: int, max_width: int = 260) -> bytes:
        """Renderiza miniatura em alta definição (2x HiDPI) para a barra lateral."""
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return b""
        page = self.doc[page_index]
        w = page.rect.width or 595.0
        scale = max_width / w
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False, annots=True)
        return pix.tobytes("png")

    # ------------------------------------------------------------------
    # Seleção, Cópia e Busca de Texto
    # ------------------------------------------------------------------
    def get_page_text(self, page_index: int) -> str:
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return ""
        return self.doc[page_index].get_text("text").strip()

    def get_all_text(self) -> str:
        if not self.doc:
            return ""
        parts = []
        for idx, page in enumerate(self.doc):
            txt = page.get_text("text").strip()
            parts.append(f"--- Página {idx + 1} ---\n{txt}")
        return "\n\n".join(parts)

    def get_words_in_rect(
        self, page_index: int, rect_coords: Tuple[float, float, float, float]
    ) -> Tuple[str, List[Tuple[float, float, float, float]]]:
        """
        Retorna (texto_selecionado, lista_de_retangulos_das_palavras)
        para todas as palavras que intersectam a caixa de seleção do mouse.
        """
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return "", []
        page = self.doc[page_index]
        sel_rect = fitz.Rect(rect_coords).normalize()
        words = page.get_text("words")  # (x0, y0, x1, y1, "word", block_no, line_no, word_no)
        selected_words = []
        word_rects = []
        for w in words:
            w_rect = fitz.Rect(w[0], w[1], w[2], w[3])
            # Verifica interseção significativa com a área selecionada
            inter = w_rect & sel_rect
            if not inter.is_empty and (inter.width * inter.height) >= 0.2 * (w_rect.width * w_rect.height):
                selected_words.append((w[5], w[6], w[7], w[4]))
                word_rects.append((w[0], w[1], w[2], w[3]))

        if not selected_words:
            # Fallback para clip direto
            clipped = page.get_textbox(sel_rect).strip()
            return clipped, ([ tuple(sel_rect) ] if clipped else [])

        # Ordena por bloco, linha e palavra para montar linhas naturais
        selected_words.sort(key=lambda item: (item[0], item[1], item[2]))
        lines = []
        current_line_key = None
        current_line_words = []
        for b_no, l_no, w_no, word_str in selected_words:
            key = (b_no, l_no)
            if current_line_key is not None and key != current_line_key:
                lines.append(" ".join(current_line_words))
                current_line_words = []
            current_line_key = key
            current_line_words.append(word_str)
        if current_line_words:
            lines.append(" ".join(current_line_words))

        return "\n".join(lines), word_rects

    def get_text_blocks(self, page_index: int) -> List[TextBlockInfo]:
        """
        Extrai linhas/blocos de texto com tamanho da fonte e cor para que o usuário
        possa clicar em qualquer texto do PDF e editá-lo diretamente.
        """
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return []
        page = self.doc[page_index]
        data = page.get_text("dict")
        result: List[TextBlockInfo] = []
        for block in data.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                bbox = line.get("bbox")
                spans = line.get("spans", [])
                if not bbox or not spans:
                    continue
                line_text = "".join(s.get("text", "") for s in spans).strip()
                if not line_text:
                    continue
                first_span = spans[0]
                fsize = float(first_span.get("size", 11.0))
                color_int = int(first_span.get("color", 0))
                r = (color_int >> 16) & 255
                g = (color_int >> 8) & 255
                b = color_int & 255
                result.append(
                    TextBlockInfo(
                        page_index=page_index,
                        rect=(bbox[0], bbox[1], bbox[2], bbox[3]),
                        text=line_text,
                        font_size=round(fsize, 1),
                        color_rgb=(r, g, b),
                    )
                )
        return result

    def find_text_block_at(
        self, page_index: int, x: float, y: float
    ) -> Optional[TextBlockInfo]:
        """Encontra a linha de texto sob o cursor (x, y em coordenadas do PDF)."""
        blocks = self.get_text_blocks(page_index)
        pt = fitz.Point(x, y)
        for blk in blocks:
            r = fitz.Rect(blk.rect)
            # Expande levemente para facilitar o clique
            r_expanded = fitz.Rect(r.x0 - 2, r.y0 - 2, r.x1 + 2, r.y1 + 2)
            if r_expanded.contains(pt):
                return blk
        return None

    def search_in_document(self, query: str) -> List[SearchMatch]:
        """Busca texto em todas as páginas do documento."""
        if not self.doc or not query.strip():
            return []
        matches: List[SearchMatch] = []
        q_lower = query.strip().lower()
        for p_idx, page in enumerate(self.doc):
            rects = page.search_for(query.strip())
            if not rects:
                continue
            page_text = page.get_text("text")
            pos = page_text.lower().find(q_lower)
            if pos >= 0:
                start = max(0, pos - 25)
                end = min(len(page_text), pos + len(query) + 35)
                snippet = page_text[start:end].replace("\n", " ").strip()
            else:
                snippet = query.strip()
            for r in rects:
                matches.append(
                    SearchMatch(
                        page_index=p_idx,
                        rect=(r.x0, r.y0, r.x1, r.y1),
                        snippet=f"Pág. {p_idx + 1}: ...{snippet}...",
                    )
                )
        return matches

    # ------------------------------------------------------------------
    # Edição de Texto e Anotações na Página
    # ------------------------------------------------------------------
    def edit_text_block(
        self,
        page_index: int,
        orig_rect: Tuple[float, float, float, float],
        new_text: str,
        font_size: float = 11.0,
        color_rgb: Tuple[int, int, int] = (0, 0, 0),
        bg_color_rgb: Optional[Tuple[int, int, int]] = None,
    ):
        """
        Substitui um bloco/linha de texto existente no PDF:
        1. Amostra a cor de fundo da borda do retângulo (se não informada)
        2. Remove o texto antigo via redaction limpa
        3. Insere o novo texto na mesma posição com a fonte e cor escolhidas.
        """
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        page = self.doc[page_index]
        rect = fitz.Rect(orig_rect)

        # Descobre cor de fundo ao redor do texto se não especificada
        if bg_color_rgb is None:
            try:
                sample_rect = fitz.Rect(rect.x0, max(0, rect.y0 - 2), rect.x0 + 4, max(2, rect.y0))
                pix = page.get_pixmap(clip=sample_rect, alpha=False)
                if pix.width > 0 and pix.height > 0:
                    bg_color_rgb = pix.pixel(0, 0)[:3]
                else:
                    bg_color_rgb = (255, 255, 255)
            except Exception:
                bg_color_rgb = (255, 255, 255)

        fill_norm = tuple(c / 255.0 for c in bg_color_rgb)
        text_norm = tuple(c / 255.0 for c in color_rgb)

        # Remove o texto original naquela caixa
        redact_rect = fitz.Rect(rect.x0 - 1, rect.y0 - 1, rect.x1 + 2, rect.y1 + 1)
        page.add_redact_annot(redact_rect, fill=fill_norm)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)

        # Se o usuário digitou novo texto, insere na linha de base correspondente
        if new_text.strip():
            baseline_y = rect.y1 - max(1.5, (rect.height - font_size) * 0.35)
            page.insert_text(
                fitz.Point(rect.x0, baseline_y),
                new_text,
                fontsize=font_size,
                fontname="helv",
                color=text_norm,
            )
        self.is_modified = True

    def add_text_box(
        self,
        page_index: int,
        x: float,
        y: float,
        text: str,
        font_size: float = 12.0,
        color_rgb: Tuple[int, int, int] = (0, 0, 0),
        bg_fill_rgb: Optional[Tuple[int, int, int]] = None,
    ):
        """Adiciona um novo texto (suporta múltiplas linhas) na posição (x, y)."""
        if not self.doc or not (0 <= page_index < len(self.doc)) or not text.strip():
            return
        self._push_undo()
        page = self.doc[page_index]
        text_norm = tuple(c / 255.0 for c in color_rgb)
        lines = text.splitlines()

        if bg_fill_rgb is not None:
            max_len = max(len(l) for l in lines)
            est_w = max_len * font_size * 0.56 + 10
            est_h = len(lines) * font_size * 1.3 + 8
            bg_rect = fitz.Rect(x - 4, y - font_size - 2, x + est_w, y - font_size + est_h)
            fill_norm = tuple(c / 255.0 for c in bg_fill_rgb)
            page.draw_rect(bg_rect, color=fill_norm, fill=fill_norm)

        curr_y = y
        for line in lines:
            page.insert_text(
                fitz.Point(x, curr_y),
                line,
                fontsize=font_size,
                fontname="helv",
                color=text_norm,
            )
            curr_y += font_size * 1.3
        self.is_modified = True

    def add_highlight_rect(
        self,
        page_index: int,
        rect_coords: Tuple[float, float, float, float],
        color_rgb: Tuple[int, int, int] = (255, 235, 59),
    ):
        """Aplica marca-texto translúcido nas palavras dentro da região ou no retângulo."""
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        page = self.doc[page_index]
        color_norm = tuple(c / 255.0 for c in color_rgb)
        _, word_rects = self.get_words_in_rect(page_index, rect_coords)
        if word_rects:
            for wr in word_rects:
                annot = page.add_highlight_annot(fitz.Rect(wr))
                annot.set_colors(stroke=color_norm)
                annot.update()
        else:
            r = fitz.Rect(rect_coords).normalize()
            page.draw_rect(r, color=None, fill=color_norm, fill_opacity=0.38)
        self.is_modified = True

    def add_redaction_rect(
        self,
        page_index: int,
        rect_coords: Tuple[float, float, float, float],
        fill_rgb: Tuple[int, int, int] = (0, 0, 0),
        label_text: str = "",
    ):
        """Aplica tarja preta (ocultação definitiva de dados sensíveis como CPF/RG/Valores)."""
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        page = self.doc[page_index]
        r = fitz.Rect(rect_coords).normalize()
        fill_norm = tuple(c / 255.0 for c in fill_rgb)
        page.add_redact_annot(
            r,
            text=label_text,
            fill=fill_norm,
            text_color=(1, 1, 1) if sum(fill_rgb) < 380 else (0, 0, 0),
        )
        page.apply_redactions()
        self.is_modified = True

    def add_freehand_stroke(
        self,
        page_index: int,
        points: List[Tuple[float, float]],
        color_rgb: Tuple[int, int, int] = (220, 38, 38),
        width: float = 2.2,
    ):
        """Desenha traço livre ou rubrica desenhada com o mouse."""
        if not self.doc or not (0 <= page_index < len(self.doc)) or len(points) < 2:
            return
        self._push_undo()
        page = self.doc[page_index]
        color_norm = tuple(c / 255.0 for c in color_rgb)
        shape = page.new_shape()
        fitz_pts = [fitz.Point(px, py) for px, py in points]
        shape.draw_polyline(fitz_pts)
        shape.finish(color=color_norm, width=width, lineCap=1, lineJoin=1)
        shape.commit()
        self.is_modified = True

    def add_image_or_signature(
        self,
        page_index: int,
        rect_coords: Tuple[float, float, float, float],
        image_path_or_bytes: Any,
    ):
        """Insere uma imagem, carimbo ou assinatura transparente (.png/.jpg) na página."""
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        page = self.doc[page_index]
        r = fitz.Rect(rect_coords).normalize()
        if isinstance(image_path_or_bytes, (bytes, bytearray)):
            page.insert_image(r, stream=image_path_or_bytes, keep_proportion=True)
        else:
            page.insert_image(r, filename=str(image_path_or_bytes), keep_proportion=True)
        self.is_modified = True

    def add_watermark_all_pages(
        self,
        text: str,
        font_size: float = 44.0,
        color_rgb: Tuple[int, int, int] = (180, 180, 180),
        opacity: float = 0.28,
    ):
        """Adiciona marca d'água em todas as páginas do documento."""
        if not self.doc or not text.strip():
            return
        self._push_undo()
        color_norm = tuple(c / 255.0 for c in color_rgb)
        for page in self.doc:
            r = page.rect
            center = fitz.Point(r.width * 0.18, r.height * 0.52)
            page.insert_text(
                center,
                text.strip(),
                fontsize=font_size,
                fontname="helv",
                color=color_norm,
                fill_opacity=opacity,
                stroke_opacity=opacity,
                morph=(center, fitz.Matrix(-35)),
            )
        self.is_modified = True

    def add_page_numbers(
        self,
        position: str = "bottom-right",
        start_number: int = 1,
        font_size: float = 10.0,
    ):
        """Numera todas as páginas automaticamente (Ex: 'Página 1 de 10')."""
        if not self.doc:
            return
        self._push_undo()
        total = len(self.doc)
        for idx, page in enumerate(self.doc):
            num = start_number + idx
            label = f"Página {num} de {total + start_number - 1}"
            r = page.rect
            if position == "bottom-center":
                x, y = r.width / 2 - 35, r.height - 22
            elif position == "bottom-left":
                x, y = 36, r.height - 22
            elif position == "top-right":
                x, y = r.width - 110, 26
            else:  # bottom-right
                x, y = r.width - 110, r.height - 22
            page.insert_text(
                fitz.Point(x, y),
                label,
                fontsize=font_size,
                fontname="helv",
                color=(0.25, 0.25, 0.25),
            )
        self.is_modified = True

    # ------------------------------------------------------------------
    # Organização de Páginas (Girar, Excluir, Mover, Inserir, Extrair)
    # ------------------------------------------------------------------
    def rotate_page(self, page_index: int, delta_angle: int = 90):
        if not self.doc or not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        page = self.doc[page_index]
        page.set_rotation((page.rotation + delta_angle) % 360)
        self.is_modified = True

    def rotate_all_pages(self, delta_angle: int = 90):
        if not self.doc:
            return
        self._push_undo()
        for page in self.doc:
            page.set_rotation((page.rotation + delta_angle) % 360)
        self.is_modified = True

    def delete_page(self, page_index: int):
        if not self.doc or len(self.doc) <= 1:
            raise ValueError("O documento precisa manter pelo menos 1 página.")
        if not (0 <= page_index < len(self.doc)):
            return
        self._push_undo()
        self.doc.delete_page(page_index)
        self.is_modified = True

    def move_page(self, from_index: int, to_index: int):
        if not self.doc:
            return
        if not (0 <= from_index < len(self.doc)) or not (0 <= to_index < len(self.doc)):
            return
        if from_index == to_index:
            return
        self._push_undo()
        self.doc.move_page(from_index, to_index)
        self.is_modified = True

    def insert_blank_page(self, at_index: int = -1):
        if not self.doc:
            return
        self._push_undo()
        w, h = self.get_page_size(0) if len(self.doc) > 0 else (595.0, 842.0)
        self.doc.new_page(pno=at_index, width=w, height=h)
        self.is_modified = True

    def append_other_pdf(self, other_pdf_path: str):
        """Anexa outro arquivo PDF ao final do documento atual."""
        if not self.doc:
            return
        self._push_undo()
        other = fitz.open(other_pdf_path)
        self.doc.insert_pdf(other)
        other.close()
        self.is_modified = True

    # ------------------------------------------------------------------
    # Utilitários Estáticos de Mercado (Merge, Split, Comprimir, Senha)
    # ------------------------------------------------------------------
    @staticmethod
    def merge_pdfs(pdf_paths: List[str], output_path: str) -> str:
        """Junta vários arquivos PDF em um único documento na ordem informada."""
        merged = fitz.open()
        for path in pdf_paths:
            src = fitz.open(path)
            merged.insert_pdf(src)
            src.close()
        merged.save(output_path, garbage=3, deflate=True)
        merged.close()
        return output_path

    @staticmethod
    def split_pdf_ranges(
        input_path: str, page_ranges_str: str, output_path: str
    ) -> str:
        """
        Extrai páginas específicas (ex: '1-3, 5, 8-10') para um novo arquivo PDF.
        """
        src = fitz.open(input_path)
        total = len(src)
        selected_indices: List[int] = []
        for part in page_ranges_str.replace(";", ",").split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a_str, b_str = part.split("-", 1)
                start = max(1, int(a_str.strip()))
                end = min(total, int(b_str.strip()))
                for p in range(start, end + 1):
                    selected_indices.append(p - 1)
            else:
                p = int(part)
                if 1 <= p <= total:
                    selected_indices.append(p - 1)

        if not selected_indices:
            src.close()
            raise ValueError("Nenhuma página válida selecionada no intervalo.")

        dst = fitz.open()
        for idx in selected_indices:
            dst.insert_pdf(src, from_page=idx, to_page=idx)
        dst.save(output_path, garbage=3, deflate=True)
        dst.close()
        src.close()
        return output_path

    @staticmethod
    def split_pdf_all_pages(input_path: str, output_dir: str) -> List[str]:
        """Separa cada página do PDF em um arquivo individual."""
        os.makedirs(output_dir, exist_ok=True)
        src = fitz.open(input_path)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        created: List[str] = []
        for idx in range(len(src)):
            dst = fitz.open()
            dst.insert_pdf(src, from_page=idx, to_page=idx)
            out_file = os.path.join(output_dir, f"{base_name}_pagina_{idx + 1:03d}.pdf")
            dst.save(out_file, garbage=3, deflate=True)
            dst.close()
            created.append(out_file)
        src.close()
        return created

    @staticmethod
    def compress_pdf(input_path: str, output_path: str) -> Tuple[int, int]:
        """
        Comprime e otimiza o PDF limpando fluxos duplicados, fontes não usadas e comprimindo streams.
        Retorna (tamanho_antes, tamanho_depois) em bytes.
        """
        size_before = os.path.getsize(input_path)
        doc = fitz.open(input_path)
        data = doc.tobytes(garbage=4, clean=True, deflate=True, deflate_images=True, deflate_fonts=True)
        doc.close()
        with open(output_path, "wb") as f:
            f.write(data)
        size_after = os.path.getsize(output_path)
        return size_before, size_after

    @staticmethod
    def protect_pdf(input_path: str, output_path: str, password: str) -> str:
        """Protege o PDF com criptografia AES-256 e senha de abertura."""
        doc = fitz.open(input_path)
        perm = int(
            fitz.PDF_PERM_ACCESSIBILITY
            | fitz.PDF_PERM_PRINT
            | fitz.PDF_PERM_COPY
            | fitz.PDF_PERM_ANNOTATE
        )
        data = doc.tobytes(
            garbage=3,
            deflate=True,
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
            permissions=perm,
        )
        doc.close()
        with open(output_path, "wb") as f:
            f.write(data)
        return output_path

    @staticmethod
    def unlock_pdf(input_path: str, output_path: str, password: str) -> str:
        """Remove a senha de um PDF protegido (mediante conhecimento da senha atual)."""
        doc = fitz.open(input_path)
        if doc.needs_pass and not doc.authenticate(password):
            doc.close()
            raise PermissionError("Senha incorreta para desbloquear o PDF.")
        data = doc.tobytes(garbage=3, deflate=True, encryption=fitz.PDF_ENCRYPT_NONE)
        doc.close()
        with open(output_path, "wb") as f:
            f.write(data)
        return output_path
