"""
MyPDF Studio - Aba de Documento PDF (Miniaturas, Busca Ctrl+F, Barra de Navegação e Canvas)
"""

from __future__ import annotations
import os
from typing import Optional, List
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QAction
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QLabel,
    QPushButton,
    QSpinBox,
    QLineEdit,
    QComboBox,
    QTabWidget,
    QMenu,
    QMessageBox,
    QInputDialog,
    QApplication,
)

from core.pdf_engine import PDFDocumentEngine, SearchMatch
from core.ocr_engine import OCREngine
from ui.canvas_widget import PDFPageCanvas
from ui.dialogs import TextViewerDialog


class PDFDocumentTab(QWidget):
    """Representa uma aba de documento PDF aberto no MyPDF Studio."""

    status_changed = pyqtSignal(str)
    title_changed = pyqtSignal(str)

    def __init__(self, file_path: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.engine = PDFDocumentEngine()
        self._search_matches: List[SearchMatch] = []

        self._build_ui()

        if file_path:
            self.load_file(file_path)
        else:
            self.engine.create_blank(1)
            self.refresh_all()

    def _build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Barra Superior de Navegação da Página, Zoom e Busca Rápida
        nav_bar = QWidget()
        nav_bar.setStyleSheet("background-color: #1e293b; border-bottom: 1px solid #334155;")
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(10, 5, 10, 5)
        nav_layout.setSpacing(8)

        self.prev_btn = QPushButton("◀ Anterior")
        self.prev_btn.setObjectName("secondaryBtn")
        self.prev_btn.clicked.connect(self.prev_page)
        nav_layout.addWidget(self.prev_btn)

        nav_layout.addWidget(QLabel("Página:"))
        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setMaximum(1)
        self.page_spin.valueChanged.connect(self._on_spin_page_changed)
        nav_layout.addWidget(self.page_spin)

        self.total_pages_lbl = QLabel("de 1")
        nav_layout.addWidget(self.total_pages_lbl)

        self.next_btn = QPushButton("Próxima ▶")
        self.next_btn.setObjectName("secondaryBtn")
        self.next_btn.clicked.connect(self.next_page)
        nav_layout.addWidget(self.next_btn)

        nav_layout.addSpacing(16)

        # Controles de Zoom
        zoom_out_btn = QPushButton("➖")
        zoom_out_btn.setObjectName("secondaryBtn")
        zoom_out_btn.setFixedWidth(36)
        zoom_out_btn.clicked.connect(lambda: self.scale_zoom(0.88))
        nav_layout.addWidget(zoom_out_btn)

        self.zoom_lbl = QLabel("150%")
        self.zoom_lbl.setMinimumWidth(48)
        self.zoom_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(self.zoom_lbl)

        zoom_in_btn = QPushButton("➕")
        zoom_in_btn.setObjectName("secondaryBtn")
        zoom_in_btn.setFixedWidth(36)
        zoom_in_btn.clicked.connect(lambda: self.scale_zoom(1.14))
        nav_layout.addWidget(zoom_in_btn)

        fit_btn = QPushButton("Ajustar Largura")
        fit_btn.setObjectName("secondaryBtn")
        fit_btn.clicked.connect(self.fit_to_width)
        nav_layout.addWidget(fit_btn)

        # Seletor de Nitidez / Supersampling de Renderização
        self.quality_combo = QComboBox()
        self.quality_combo.addItem("✨ Nitidez Ultra HD (300 DPI)", 2.5)
        self.quality_combo.addItem("💎 Nitidez Máxima (400 DPI)", 3.5)
        self.quality_combo.addItem("⚡ Nitidez Padrão (180 DPI)", 1.6)
        self.quality_combo.setCurrentIndex(0)
        self.quality_combo.setToolTip("Controla a resolução interna de renderização (Supersampling Anti-Aliasing)")
        self.quality_combo.currentIndexChanged.connect(self._on_quality_changed)
        nav_layout.addWidget(self.quality_combo)

        nav_layout.addStretch()

        # Busca Rápida (Ctrl+F)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Buscar texto no PDF (Ctrl+F)...")
        self.search_input.setMinimumWidth(230)
        self.search_input.returnPressed.connect(self.run_search)
        nav_layout.addWidget(self.search_input)

        search_btn = QPushButton("Buscar")
        search_btn.setObjectName("secondaryBtn")
        search_btn.clicked.connect(self.run_search)
        nav_layout.addWidget(search_btn)

        root_layout.addWidget(nav_bar)

        # 2. Banner Inteligente de OCR (aparece quando a página não possui texto selecionável)
        self.ocr_banner = QWidget()
        self.ocr_banner.setStyleSheet(
            "background-color: #1e3a8a; color: #ffffff; border-bottom: 1px solid #3b82f6;"
        )
        b_layout = QHBoxLayout(self.ocr_banner)
        b_layout.setContentsMargins(14, 6, 14, 6)
        self.ocr_banner_lbl = QLabel(
            "🔍 Esta página parece ser uma imagem ou documento escaneado (sem texto selecionável)."
        )
        b_layout.addWidget(self.ocr_banner_lbl)
        b_layout.addStretch()
        ocr_now_btn = QPushButton("⚡ Aplicar OCR Agora (Tornar Texto Selecionável)")
        ocr_now_btn.setStyleSheet(
            "background-color: #f59e0b; color: #0f172a; font-weight: bold; padding: 5px 12px; border-radius: 5px;"
        )
        ocr_now_btn.clicked.connect(self.run_ocr_current_page)
        b_layout.addWidget(ocr_now_btn)
        root_layout.addWidget(self.ocr_banner)
        self.ocr_banner.setVisible(False)

        # 3. Divisor Principal: Painel Lateral (Miniaturas + Busca) | Área Central (Canvas)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.side_tabs = QTabWidget()
        self.side_tabs.setMinimumWidth(195)
        self.side_tabs.setMaximumWidth(270)

        # Aba Lateral 1: Miniaturas de Páginas
        self.thumb_list = QListWidget()
        self.thumb_list.setIconSize(QSize(120, 165))
        self.thumb_list.setSpacing(6)
        self.thumb_list.currentRowChanged.connect(self._on_thumbnail_clicked)
        self.thumb_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.thumb_list.customContextMenuRequested.connect(self._show_thumb_context_menu)
        self.side_tabs.addTab(self.thumb_list, "📄 Páginas")

        # Aba Lateral 2: Resultados da Busca
        self.search_list = QListWidget()
        self.search_list.currentRowChanged.connect(self._on_search_result_clicked)
        self.side_tabs.addTab(self.search_list, "🔍 Busca")

        splitter.addWidget(self.side_tabs)

        # Área Central com Rolagem para o Canvas
        self.scroll_area = QScrollArea()
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setWidgetResizable(False)

        self.canvas = PDFPageCanvas(self.engine, self)
        self.canvas.status_message.connect(self.status_changed.emit)
        self.canvas.document_modified.connect(self._on_canvas_modified)
        self.canvas.zoom_requested.connect(self.scale_zoom)

        self.scroll_area.setWidget(self.canvas)
        splitter.addWidget(self.scroll_area)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root_layout.addWidget(splitter, 1)

    # ------------------------------------------------------------------
    # Abertura e Salvamento
    # ------------------------------------------------------------------
    def load_file(self, file_path: str) -> bool:
        try:
            self.engine.open(file_path)
        except PermissionError:
            pw, ok = QInputDialog.getText(
                self,
                "PDF Protegido por Senha",
                f"Digite a senha para abrir '{os.path.basename(file_path)}':",
                QLineEdit.EchoMode.Password,
            )
            if not ok or not pw:
                return False
            try:
                self.engine.open(file_path, password=pw)
            except PermissionError:
                QMessageBox.warning(
                    self,
                    "Senha Incorreta",
                    f"A senha informada para '{os.path.basename(file_path)}' está incorreta.",
                )
                return False
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Erro ao Abrir PDF",
                    f"Não foi possível abrir o arquivo:\n{e}",
                )
                return False
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erro ao Abrir PDF",
                f"Não foi possível abrir o arquivo:\n{e}",
            )
            return False

        self.refresh_all(reset_page=True)
        return True

    def get_tab_title(self) -> str:
        name = os.path.basename(self.engine.file_path) if self.engine.file_path else "Novo_Documento.pdf"
        return f"*{name}" if self.engine.is_modified else name

    # ------------------------------------------------------------------
    # Atualização de Interface e Miniaturas
    # ------------------------------------------------------------------
    def refresh_all(self, reset_page: bool = False):
        total = max(1, self.engine.page_count)
        self.page_spin.blockSignals(True)
        self.page_spin.setMaximum(total)
        if reset_page:
            self.canvas.page_index = 0
        self.page_spin.setValue(self.canvas.page_index + 1)
        self.page_spin.blockSignals(False)
        self.total_pages_lbl.setText(f"de {total}")

        self._rebuild_thumbnails()
        self.canvas.reload_page()
        self._check_if_page_needs_ocr()
        self.title_changed.emit(self.get_tab_title())

    def _rebuild_thumbnails(self):
        self.thumb_list.blockSignals(True)
        self.thumb_list.clear()
        for idx in range(self.engine.page_count):
            png_bytes = self.engine.render_thumbnail_png(idx, max_width=260)
            pix = QPixmap()
            pix.loadFromData(png_bytes, "PNG")
            item = QListWidgetItem(QIcon(pix), f"Página {idx + 1}")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.thumb_list.addItem(item)
        if 0 <= self.canvas.page_index < self.thumb_list.count():
            self.thumb_list.setCurrentRow(self.canvas.page_index)
        self.thumb_list.blockSignals(False)

    def _on_quality_changed(self, idx: int):
        factor = float(self.quality_combo.currentData() or 2.5)
        self.canvas.set_render_quality(factor)
        self.status_changed.emit(f"Modo de visualização atualizado: {self.quality_combo.currentText()}")

    def _check_if_page_needs_ocr(self):
        if not self.engine.doc or self.engine.page_count == 0:
            self.ocr_banner.setVisible(False)
            return
        txt = self.engine.get_page_text(self.canvas.page_index)
        page = self.engine.doc[self.canvas.page_index]
        has_images = len(page.get_images()) > 0
        self.ocr_banner.setVisible(len(txt) < 10 and has_images)

    def _on_canvas_modified(self):
        # Atualiza a miniatura da página atual
        idx = self.canvas.page_index
        if 0 <= idx < self.thumb_list.count():
            png_bytes = self.engine.render_thumbnail_png(idx, max_width=260)
            pix = QPixmap()
            pix.loadFromData(png_bytes, "PNG")
            self.thumb_list.item(idx).setIcon(QIcon(pix))
        self.title_changed.emit(self.get_tab_title())

    # ------------------------------------------------------------------
    # Navegação de Página e Zoom
    # ------------------------------------------------------------------
    def go_to_page(self, page_index: int):
        if not self.engine.doc:
            return
        page_index = max(0, min(page_index, self.engine.page_count - 1))
        self.canvas.search_highlight_rects_pdf.clear()
        self.canvas.reload_page(page_index=page_index)
        self.page_spin.blockSignals(True)
        self.page_spin.setValue(page_index + 1)
        self.page_spin.blockSignals(False)
        self.thumb_list.blockSignals(True)
        self.thumb_list.setCurrentRow(page_index)
        self.thumb_list.blockSignals(False)
        self._check_if_page_needs_ocr()

    def prev_page(self):
        if self.canvas.page_index > 0:
            self.go_to_page(self.canvas.page_index - 1)

    def next_page(self):
        if self.canvas.page_index < self.engine.page_count - 1:
            self.go_to_page(self.canvas.page_index + 1)

    def _on_spin_page_changed(self, val: int):
        self.go_to_page(val - 1)

    def _on_thumbnail_clicked(self, row: int):
        if row >= 0:
            self.go_to_page(row)

    def scale_zoom(self, factor: float):
        new_z = max(0.4, min(3.8, self.canvas.zoom * factor))
        self.canvas.reload_page(new_zoom=new_z)
        self.zoom_lbl.setText(f"{int(round(new_z * 100))}%")

    def fit_to_width(self):
        if not self.engine.doc:
            return
        pw, _ = self.engine.get_page_size(self.canvas.page_index)
        viewport_w = max(400, self.scroll_area.viewport().width() - 40)
        new_z = viewport_w / max(1.0, pw)
        self.canvas.reload_page(new_zoom=new_z)
        self.zoom_lbl.setText(f"{int(round(new_z * 100))}%")

    # ------------------------------------------------------------------
    # Busca (Ctrl+F)
    # ------------------------------------------------------------------
    def focus_search(self):
        self.search_input.setFocus()
        self.search_input.selectAll()

    def run_search(self):
        q = self.search_input.text().strip()
        self.search_list.clear()
        self._search_matches = self.engine.search_in_document(q)
        if not self._search_matches:
            self.canvas.search_highlight_rects_pdf.clear()
            self.canvas.update()
            self.status_changed.emit(f"Nenhuma ocorrência encontrada para '{q}'.")
            return

        for m in self._search_matches:
            self.search_list.addItem(m.snippet)

        self.side_tabs.setCurrentIndex(1)
        self.search_list.setCurrentRow(0)
        self.status_changed.emit(f"{len(self._search_matches)} ocorrências encontradas para '{q}'.")

    def _on_search_result_clicked(self, row: int):
        if 0 <= row < len(self._search_matches):
            match = self._search_matches[row]
            self.go_to_page(match.page_index)
            # Destaca todas as ocorrências daquela mesma página
            self.canvas.search_highlight_rects_pdf = [
                m.rect for m in self._search_matches if m.page_index == match.page_index
            ]
            self.canvas.update()

    # ------------------------------------------------------------------
    # OCR na Página Atual ou no Documento Todo
    # ------------------------------------------------------------------
    def run_ocr_current_page(self):
        if not self.engine.doc:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_changed.emit("Executando OCR na página atual... aguarde.")
        QApplication.processEvents()
        try:
            self.engine._push_undo()
            ocr = OCREngine.get_instance()
            extracted_txt = ocr.make_page_searchable(self.engine.doc, self.canvas.page_index)
            self.engine.is_modified = True
            self.canvas.reload_page()
            self._check_if_page_needs_ocr()
            self.title_changed.emit(self.get_tab_title())
            QApplication.restoreOverrideCursor()

            if extracted_txt.strip():
                dlg = TextViewerDialog(
                    self,
                    title=f"Texto Reconhecido por OCR (Página {self.canvas.page_index + 1})",
                    text=extracted_txt,
                )
                dlg.exec()
                self.status_changed.emit(
                    "OCR concluído! O texto da página agora também pode ser selecionado direto com o mouse."
                )
            else:
                QMessageBox.information(
                    self, "OCR", "Nenhum texto legível foi encontrado na imagem desta página."
                )
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Erro no OCR", str(e))

    def run_ocr_entire_document(self):
        if not self.engine.doc:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.engine._push_undo()
            ocr = OCREngine.get_instance()

            def _prog(cur: int, tot: int):
                self.status_changed.emit(f"Executando OCR: página {cur} de {tot}...")
                QApplication.processEvents()

            all_text = ocr.make_document_searchable(self.engine.doc, progress_callback=_prog)
            self.engine.is_modified = True
            self.canvas.reload_page()
            self._check_if_page_needs_ocr()
            self.title_changed.emit(self.get_tab_title())
            QApplication.restoreOverrideCursor()

            dlg = TextViewerDialog(
                self,
                title="Texto Completo Extraído (OCR em Todo o PDF)",
                text=all_text,
            )
            dlg.exec()
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Erro no OCR", str(e))

    # ------------------------------------------------------------------
    # Menu de Contexto nas Miniaturas (Organizar Páginas)
    # ------------------------------------------------------------------
    def _show_thumb_context_menu(self, pos):
        item = self.thumb_list.itemAt(pos)
        if not item:
            return
        idx = self.thumb_list.row(item)
        menu = QMenu(self)

        act_rot_r = QAction("🔄 Girar 90° à Direita", self)
        act_rot_r.triggered.connect(lambda: self._rotate_page_at(idx, 90))
        menu.addAction(act_rot_r)

        act_rot_l = QAction("↩️ Girar 90° à Esquerda", self)
        act_rot_l.triggered.connect(lambda: self._rotate_page_at(idx, -90))
        menu.addAction(act_rot_l)

        menu.addSeparator()

        if idx > 0:
            act_up = QAction("⬆️ Mover Página para Cima", self)
            act_up.triggered.connect(lambda: self._move_page(idx, idx - 1))
            menu.addAction(act_up)

        if idx < self.engine.page_count - 1:
            act_down = QAction("⬇️ Mover Página para Baixo", self)
            act_down.triggered.connect(lambda: self._move_page(idx, idx + 1))
            menu.addAction(act_down)

        act_blank = QAction("📄 Inserir Página em Branco Após Esta", self)
        act_blank.triggered.connect(lambda: self._insert_blank_after(idx))
        menu.addAction(act_blank)

        menu.addSeparator()

        act_del = QAction("🗑️ Excluir Esta Página", self)
        act_del.triggered.connect(lambda: self._delete_page_at(idx))
        menu.addAction(act_del)

        menu.exec(self.thumb_list.mapToGlobal(pos))

    def _rotate_page_at(self, idx: int, angle: int):
        self.engine.rotate_page(idx, angle)
        self.refresh_all()

    def _move_page(self, from_idx: int, to_idx: int):
        self.engine.move_page(from_idx, to_idx)
        self.canvas.page_index = to_idx
        self.refresh_all()

    def _insert_blank_after(self, idx: int):
        self.engine.insert_blank_page(at_index=idx + 1)
        self.canvas.page_index = idx + 1
        self.refresh_all()

    def _delete_page_at(self, idx: int):
        try:
            self.engine.delete_page(idx)
            self.canvas.page_index = max(0, min(idx, self.engine.page_count - 1))
            self.refresh_all()
        except Exception as e:
            QMessageBox.warning(self, "Aviso", str(e))
