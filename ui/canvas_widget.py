"""
MyPDF Studio - Canvas Interativo de Visualização, Seleção de Texto e Edição de Página
"""

from __future__ import annotations
from typing import List, Tuple, Optional, Callable
from PyQt6.QtCore import Qt, QRect, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import (
    QImage,
    QPixmap,
    QPainter,
    QPen,
    QColor,
    QBrush,
    QCursor,
    QAction,
    QKeySequence,
    QGuiApplication,
)
from PyQt6.QtWidgets import QWidget, QMenu, QMessageBox

from core.pdf_engine import PDFDocumentEngine, TextBlockInfo
from ui.dialogs import TextEditDialog, SignatureOrImageDialog


class PDFPageCanvas(QWidget):
    """
    Renderiza a página atual do PDF em alta definição (Supersampling Ultra HD / Retina)
    e gerencia a interação com o mouse:
    - 'select'    : Selecionar texto com o mouse (Ctrl+C, menu de contexto, grifar ou ocultar seleção)
    - 'edit_text' : Clicar em qualquer linha/bloco de texto existente do PDF para alterar seu texto
    - 'add_text'  : Clicar em qualquer ponto da página para inserir novo texto
    - 'highlight' : Arrastar sobre o texto para aplicar Marca-Texto
    - 'redact'    : Arrastar sobre dados sensíveis para aplicar Tarja Preta definitiva
    - 'draw'      : Desenhar à mão livre / rubrica direto na página
    - 'signature' : Clicar ou arrastar um retângulo para inserir Assinatura Digital ou Imagem
    """

    status_message = pyqtSignal(str)
    document_modified = pyqtSignal()
    zoom_requested = pyqtSignal(float)  # Fator multiplicador quando usa Ctrl + Scroll

    def __init__(self, engine: PDFDocumentEngine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.page_index: int = 0
        self.zoom: float = 1.50
        self.supersample: float = 2.5  # Ultra HD 300 DPI Supersampling
        self.tool_mode: str = "select"

        self._pixmap: Optional[QPixmap] = None
        self._logical_w: int = 600
        self._logical_h: int = 800
        self._text_blocks: List[TextBlockInfo] = []
        self._hovered_block: Optional[TextBlockInfo] = None

        # Estado de seleção com o mouse
        self._dragging: bool = False
        self._drag_start: QPointF = QPointF()
        self._drag_current: QPointF = QPointF()
        self._selected_word_rects_pdf: List[Tuple[float, float, float, float]] = []
        self._selected_text: str = ""
        self._last_sel_rect_pdf: Optional[Tuple[float, float, float, float]] = None

        # Resultados de busca (Ctrl+F) na página atual
        self.search_highlight_rects_pdf: List[Tuple[float, float, float, float]] = []

        # Traço livre em andamento
        self._freehand_points_pdf: List[Tuple[float, float]] = []
        self.highlight_color_rgb: Tuple[int, int, int] = (255, 235, 59)
        self.draw_color_rgb: Tuple[int, int, int] = (220, 38, 38)

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # ------------------------------------------------------------------
    # Conversão de Coordenadas (Tela <-> PDF)
    # ------------------------------------------------------------------
    def _screen_to_pdf_pt(self, pt: QPointF) -> Tuple[float, float]:
        return (pt.x() / self.zoom, pt.y() / self.zoom)

    def _screen_to_pdf_rect(self, p1: QPointF, p2: QPointF) -> Tuple[float, float, float, float]:
        x0 = min(p1.x(), p2.x()) / self.zoom
        y0 = min(p1.y(), p2.y()) / self.zoom
        x1 = max(p1.x(), p2.x()) / self.zoom
        y1 = max(p1.y(), p2.y()) / self.zoom
        return (x0, y0, x1, y1)

    def _pdf_rect_to_screen(self, r: Tuple[float, float, float, float]) -> QRectF:
        return QRectF(
            r[0] * self.zoom,
            r[1] * self.zoom,
            (r[2] - r[0]) * self.zoom,
            (r[3] - r[1]) * self.zoom,
        )

    # ------------------------------------------------------------------
    # Atualização da Renderização
    # ------------------------------------------------------------------
    def set_tool_mode(self, mode: str):
        self.tool_mode = mode
        self._hovered_block = None
        if mode in ("select", "highlight"):
            self.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
        elif mode == "edit_text":
            self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            self._text_blocks = self.engine.get_text_blocks(self.page_index)
        else:
            self.setCursor(QCursor(Qt.CursorShape.CrossCursor))
        self.update()

    def set_render_quality(self, supersample: float):
        """Define o fator de Supersampling (ex: 1.5 = HD, 2.5 = Ultra HD 300 DPI, 3.5 = Máxima 400 DPI)."""
        self.supersample = max(1.0, min(4.0, supersample))
        self.reload_page()

    def reload_page(self, page_index: Optional[int] = None, new_zoom: Optional[float] = None):
        if page_index is not None:
            self.page_index = page_index
            self._selected_word_rects_pdf.clear()
            self._selected_text = ""
            self._last_sel_rect_pdf = None
        if new_zoom is not None:
            self.zoom = max(0.35, min(4.5, new_zoom))

        if not self.engine.doc or self.engine.page_count == 0:
            self._pixmap = None
            self.setFixedSize(600, 800)
            self.update()
            return

        self.page_index = max(0, min(self.page_index, self.engine.page_count - 1))
        dpr = max(1.0, float(self.devicePixelRatioF() if hasattr(self, "devicePixelRatioF") else 1.0))

        # Renderiza com Supersampling (ex: 2.5x / 300 DPI) e faz downsampling suave (SmoothTransformation)
        # para eliminar qualquer serrilhado ou variação de espessura nas fontes do PDF
        rgb_bytes, pix_w, pix_h, stride, logical_w, logical_h = self.engine.render_page_raw_rgb(
            self.page_index, zoom=self.zoom, supersample=max(self.supersample, dpr * 1.8)
        )
        qimg = QImage(rgb_bytes, pix_w, pix_h, stride, QImage.Format.Format_RGB888).copy()

        target_phys_w = max(1, int(round(logical_w * dpr)))
        target_phys_h = max(1, int(round(logical_h * dpr)))
        if (pix_w, pix_h) != (target_phys_w, target_phys_h):
            qimg = qimg.scaled(
                target_phys_w,
                target_phys_h,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

        pix = QPixmap.fromImage(qimg)
        pix.setDevicePixelRatio(dpr)
        self._pixmap = pix
        self._logical_w = logical_w
        self._logical_h = logical_h
        self.setFixedSize(logical_w, logical_h)
        self._text_blocks = self.engine.get_text_blocks(self.page_index)
        self.update()

    def copy_selected_text(self) -> bool:
        if self._selected_text.strip():
            QGuiApplication.clipboard().setText(self._selected_text)
            self.status_message.emit(
                f"Texto copiado para a área de transferência! ({len(self._selected_text)} caracteres)"
            )
            return True
        return False

    # ------------------------------------------------------------------
    # Desenho (Paint Event)
    # ------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        if not self._pixmap:
            painter.fillRect(self.rect(), QColor(30, 41, 59))
            return

        # 1. Página renderizada do PDF em Ultra HD + Borda sutil de folha de papel
        painter.drawPixmap(0, 0, self._pixmap)
        painter.setPen(QPen(QColor(148, 163, 184, 110), 1.0))
        painter.drawRect(0, 0, self._logical_w - 1, self._logical_h - 1)

        # 2. Destaques de Busca (Ctrl+F) em laranja/amarelo vivo
        for sr in self.search_highlight_rects_pdf:
            qrect = self._pdf_rect_to_screen(sr)
            painter.fillRect(qrect, QColor(250, 204, 21, 120))
            painter.setPen(QPen(QColor(217, 119, 6), 1.5))
            painter.drawRect(qrect)

        # 3. No modo 'edit_text', exibe bordas pontilhadas suaves nos blocos de texto editáveis
        if self.tool_mode == "edit_text":
            for blk in self._text_blocks:
                qrect = self._pdf_rect_to_screen(blk.rect)
                is_hover = self._hovered_block is not None and self._hovered_block.rect == blk.rect
                if is_hover:
                    painter.fillRect(qrect, QColor(59, 130, 246, 55))
                    painter.setPen(QPen(QColor(37, 99, 235), 2.0, Qt.PenStyle.SolidLine))
                else:
                    painter.setPen(QPen(QColor(59, 130, 246, 130), 1.0, Qt.PenStyle.DashLine))
                painter.drawRect(qrect)

        # 4. Palavras selecionadas pelo usuário (estilo seleção azul de leitor PDF)
        for wr in self._selected_word_rects_pdf:
            qrect = self._pdf_rect_to_screen(wr)
            painter.fillRect(qrect, QColor(37, 99, 235, 95))

        # 5. Caixa de arrasto ativa
        if self._dragging and self.tool_mode in ("select", "highlight", "redact", "signature"):
            sel_qrect = QRectF(self._drag_start, self._drag_current).normalized()
            if self.tool_mode == "highlight":
                r, g, b = self.highlight_color_rgb
                painter.fillRect(sel_qrect, QColor(r, g, b, 90))
                painter.setPen(QPen(QColor(r, g, b), 1.5))
            elif self.tool_mode == "redact":
                painter.fillRect(sel_qrect, QColor(0, 0, 0, 150))
                painter.setPen(QPen(QColor(220, 38, 38), 1.5, Qt.PenStyle.DashLine))
            else:
                painter.fillRect(sel_qrect, QColor(59, 130, 246, 40))
                painter.setPen(QPen(QColor(37, 99, 235), 1.2, Qt.PenStyle.DashLine))
            painter.drawRect(sel_qrect)

        # 6. Traço livre em andamento
        if self._dragging and self.tool_mode == "draw" and len(self._freehand_points_pdf) > 1:
            r, g, b = self.draw_color_rgb
            painter.setPen(
                QPen(
                    QColor(r, g, b),
                    2.2 * self.zoom,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            for i in range(len(self._freehand_points_pdf) - 1):
                p1 = self._freehand_points_pdf[i]
                p2 = self._freehand_points_pdf[i + 1]
                painter.drawLine(
                    QPointF(p1[0] * self.zoom, p1[1] * self.zoom),
                    QPointF(p2[0] * self.zoom, p2[1] * self.zoom),
                )

        painter.end()

    # ------------------------------------------------------------------
    # Eventos de Teclado e Mouse
    # ------------------------------------------------------------------
    def keyPressEvent(self, event):
        if event.matches(
            QKeySequence.StandardKey.Copy
        ) or (
            event.key() == Qt.Key.Key_C
            and (event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        ):
            if self.copy_selected_text():
                event.accept()
                return
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            factor = 1.12 if delta > 0 else 0.89
            self.zoom_requested.emit(factor)
            event.accept()
            return
        super().wheelEvent(event)

    def mousePressEvent(self, event):
        if not self.engine.doc:
            return
        pos = event.position()
        pdf_x, pdf_y = self._screen_to_pdf_pt(pos)

        if event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint(), pdf_x, pdf_y)
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        # Modo 1: Clicar em bloco de texto existente para editar
        if self.tool_mode == "edit_text":
            blk = self.engine.find_text_block_at(self.page_index, pdf_x, pdf_y)
            if blk:
                self._open_edit_existing_block(blk)
            else:
                # Se clicou em área vazia no modo editar texto, oferece adicionar novo texto ali
                self._open_add_new_text(pdf_x, pdf_y)
            return

        # Modo 2: Clicar para adicionar novo texto
        if self.tool_mode == "add_text":
            self._open_add_new_text(pdf_x, pdf_y)
            return

        # Demais modos baseados em arrastar
        self._dragging = True
        self._drag_start = pos
        self._drag_current = pos

        if self.tool_mode == "draw":
            self._freehand_points_pdf = [(pdf_x, pdf_y)]
        elif self.tool_mode == "select":
            self._selected_word_rects_pdf.clear()
            self._selected_text = ""
            self._last_sel_rect_pdf = None
        self.update()

    def mouseMoveEvent(self, event):
        pos = event.position()
        pdf_x, pdf_y = self._screen_to_pdf_pt(pos)

        if not self._dragging:
            if self.tool_mode == "edit_text":
                blk = self.engine.find_text_block_at(self.page_index, pdf_x, pdf_y)
                if blk != self._hovered_block:
                    self._hovered_block = blk
                    if blk:
                        self.status_message.emit(f"Clique para editar: \"{blk.text[:65]}\"")
                    self.update()
            return

        self._drag_current = pos
        if self.tool_mode == "select":
            rect_pdf = self._screen_to_pdf_rect(self._drag_start, self._drag_current)
            txt, word_rects = self.engine.get_words_in_rect(self.page_index, rect_pdf)
            self._selected_text = txt
            self._selected_word_rects_pdf = word_rects
            self._last_sel_rect_pdf = rect_pdf
        elif self.tool_mode == "draw":
            self._freehand_points_pdf.append((pdf_x, pdf_y))

        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self._dragging:
            return
        self._dragging = False
        self._drag_current = event.position()
        rect_pdf = self._screen_to_pdf_rect(self._drag_start, self._drag_current)
        w_pdf = abs(rect_pdf[2] - rect_pdf[0])
        h_pdf = abs(rect_pdf[3] - rect_pdf[1])

        if self.tool_mode == "select":
            if self._selected_text.strip():
                # Já copia ou avisa na barra de status
                self.status_message.emit(
                    f"Texto selecionado ({len(self._selected_text)} caracteres). Pressione Ctrl+C para copiar ou clique com o botão direito."
                )
            else:
                # Se foi um clique simples sobre uma palavra, seleciona a linha inteira!
                pdf_x, pdf_y = self._screen_to_pdf_pt(self._drag_current)
                blk = self.engine.find_text_block_at(self.page_index, pdf_x, pdf_y)
                if blk:
                    self._selected_text = blk.text
                    self._selected_word_rects_pdf = [blk.rect]
                    self._last_sel_rect_pdf = blk.rect
                    self.status_message.emit(
                        f"Linha selecionada: \"{blk.text[:50]}\" — Pressione Ctrl+C para copiar."
                    )

        elif self.tool_mode == "highlight" and (w_pdf > 3 or h_pdf > 3):
            self.engine.add_highlight_rect(self.page_index, rect_pdf, self.highlight_color_rgb)
            self.reload_page()
            self.document_modified.emit()
            self.status_message.emit("Marca-texto aplicado!")

        elif self.tool_mode == "redact" and (w_pdf > 4 and h_pdf > 4):
            self.engine.add_redaction_rect(self.page_index, rect_pdf, fill_rgb=(0, 0, 0))
            self.reload_page()
            self.document_modified.emit()
            self.status_message.emit("Tarja preta (ocultação de dados) aplicada!")

        elif self.tool_mode == "draw" and len(self._freehand_points_pdf) > 1:
            self.engine.add_freehand_stroke(
                self.page_index, self._freehand_points_pdf, color_rgb=self.draw_color_rgb
            )
            self._freehand_points_pdf.clear()
            self.reload_page()
            self.document_modified.emit()
            self.status_message.emit("Traço adicionado à página!")

        elif self.tool_mode == "signature":
            if w_pdf < 25 or h_pdf < 15:
                # Define tamanho padrão de assinatura caso o usuário tenha apenas clicado
                rect_pdf = (rect_pdf[0], rect_pdf[1], rect_pdf[0] + 170, rect_pdf[1] + 65)
            self._open_signature_dialog(rect_pdf)

        self.update()

    def mouseDoubleClickEvent(self, event):
        """Clique duplo em qualquer texto abre a opção de copiar ou editar na hora."""
        if not self.engine.doc:
            return
        pdf_x, pdf_y = self._screen_to_pdf_pt(event.position())
        blk = self.engine.find_text_block_at(self.page_index, pdf_x, pdf_y)
        if blk:
            if self.tool_mode == "select":
                self._selected_text = blk.text
                self._selected_word_rects_pdf = [blk.rect]
                self.copy_selected_text()
                self.update()
            else:
                self._open_edit_existing_block(blk)

    # ------------------------------------------------------------------
    # Ações Interativas (Editar Texto, Adicionar Texto, Assinatura, Menu Contexto)
    # ------------------------------------------------------------------
    def _open_edit_existing_block(self, blk: TextBlockInfo):
        dlg = TextEditDialog(
            self,
            title="Editar Texto do PDF",
            initial_text=blk.text,
            initial_size=blk.font_size,
            initial_color=blk.color_rgb,
            is_new_text=False,
        )
        if dlg.exec():
            new_txt, fsize, color_rgb, _ = dlg.get_result()
            self.engine.edit_text_block(
                self.page_index,
                blk.rect,
                new_txt,
                font_size=fsize,
                color_rgb=color_rgb,
            )
            self.reload_page()
            self.document_modified.emit()
            self.status_message.emit("Texto da página atualizado com sucesso!")

    def _open_add_new_text(self, pdf_x: float, pdf_y: float):
        dlg = TextEditDialog(
            self,
            title="Adicionar Novo Texto na Página",
            initial_text="",
            initial_size=12.0,
            initial_color=(0, 0, 0),
            is_new_text=True,
        )
        if dlg.exec():
            txt, fsize, color_rgb, white_bg = dlg.get_result()
            if txt.strip():
                self.engine.add_text_box(
                    self.page_index,
                    pdf_x,
                    pdf_y,
                    txt,
                    font_size=fsize,
                    color_rgb=color_rgb,
                    bg_fill_rgb=(255, 255, 255) if white_bg else None,
                )
                self.reload_page()
                self.document_modified.emit()
                self.status_message.emit("Novo texto inserido na página!")

    def _open_signature_dialog(self, rect_pdf: Tuple[float, float, float, float]):
        dlg = SignatureOrImageDialog(self)
        if dlg.exec():
            payload = dlg.result_png_bytes or dlg.result_file_path
            if payload:
                self.engine.add_image_or_signature(self.page_index, rect_pdf, payload)
                self.reload_page()
                self.document_modified.emit()
                self.status_message.emit("Assinatura / Imagem inserida na página!")

    def _show_context_menu(self, global_pos, pdf_x: float, pdf_y: float):
        menu = QMenu(self)
        blk = self.engine.find_text_block_at(self.page_index, pdf_x, pdf_y)

        if self._selected_text.strip():
            act_copy = QAction("📋 Copiar Texto Selecionado (Ctrl+C)", self)
            act_copy.triggered.connect(self.copy_selected_text)
            menu.addAction(act_copy)

            if self._last_sel_rect_pdf:
                act_hl = QAction("🖍️ Grifar Seleção (Marca-Texto)", self)
                act_hl.triggered.connect(lambda: self._apply_quick_highlight(self._last_sel_rect_pdf))
                menu.addAction(act_hl)

                act_red = QAction("⬛ Aplicar Tarja Preta na Seleção", self)
                act_red.triggered.connect(lambda: self._apply_quick_redact(self._last_sel_rect_pdf))
                menu.addAction(act_red)
            menu.addSeparator()

        if blk:
            act_edit_blk = QAction(f"✏️ Editar Texto: \"{blk.text[:35]}...\"", self)
            act_edit_blk.triggered.connect(lambda: self._open_edit_existing_block(blk))
            menu.addAction(act_edit_blk)

            act_copy_blk = QAction("📋 Copiar Esta Linha", self)
            act_copy_blk.triggered.connect(
                lambda: QGuiApplication.clipboard().setText(blk.text)
            )
            menu.addAction(act_copy_blk)
            menu.addSeparator()

        act_add_txt = QAction("➕ Adicionar Novo Texto Aqui...", self)
        act_add_txt.triggered.connect(lambda: self._open_add_new_text(pdf_x, pdf_y))
        menu.addAction(act_add_txt)

        act_sig = QAction("✍️ Inserir Assinatura / Imagem Aqui...", self)
        act_sig.triggered.connect(
            lambda: self._open_signature_dialog((pdf_x, pdf_y, pdf_x + 170, pdf_y + 65))
        )
        menu.addAction(act_sig)

        menu.addSeparator()
        act_copy_page = QAction("📄 Copiar Todo o Texto Desta Página", self)
        act_copy_page.triggered.connect(self._copy_all_page_text)
        menu.addAction(act_copy_page)

        menu.exec(global_pos)

    def _apply_quick_highlight(self, rect_pdf: Tuple[float, float, float, float]):
        self.engine.add_highlight_rect(self.page_index, rect_pdf, self.highlight_color_rgb)
        self.reload_page()
        self.document_modified.emit()

    def _apply_quick_redact(self, rect_pdf: Tuple[float, float, float, float]):
        self.engine.add_redaction_rect(self.page_index, rect_pdf, fill_rgb=(0, 0, 0))
        self.reload_page()
        self.document_modified.emit()

    def _copy_all_page_text(self):
        txt = self.engine.get_page_text(self.page_index)
        if txt:
            QGuiApplication.clipboard().setText(txt)
            self.status_message.emit(f"Todo o texto da página {self.page_index + 1} foi copiado!")
        else:
            self.status_message.emit(
                "Esta página parece escaneada (sem texto nativo). Use o botão 'OCR' na barra superior!"
            )
