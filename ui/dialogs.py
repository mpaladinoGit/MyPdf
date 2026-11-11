"""
MyPDF Studio - Diálogos de Edição, Assinatura Digital, OCR, Juntar/Dividir e Central de Conversões
"""

from __future__ import annotations
import os
import io
from typing import List, Tuple, Optional
from PyQt6.QtCore import Qt, QPoint, QRect, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont, QClipboard
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QCheckBox,
    QColorDialog,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QGroupBox,
    QWidget,
    QTabWidget,
)

from core.pdf_engine import PDFDocumentEngine
from core.converter import DocumentConverter


# ======================================================================
# 1. Diálogo para Editar ou Inserir Texto na Página do PDF
# ======================================================================
class TextEditDialog(QDialog):
    def __init__(
        self,
        parent=None,
        title: str = "Editar Texto do PDF",
        initial_text: str = "",
        initial_size: float = 12.0,
        initial_color: Tuple[int, int, int] = (0, 0, 0),
        is_new_text: bool = False,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(480, 320)
        self.chosen_color = initial_color

        layout = QVBoxLayout(self)
        info_lbl = QLabel(
            "Digite o novo texto abaixo (deixe em branco para apagar o trecho original):"
            if not is_new_text
            else "Digite o texto que deseja inserir na posição clicada:"
        )
        info_lbl.setWordWrap(True)
        layout.addWidget(info_lbl)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlainText(initial_text)
        self.text_edit.selectAll()
        layout.addWidget(self.text_edit)

        form = QHBoxLayout()
        form.addWidget(QLabel("Tamanho da fonte:"))
        self.size_spin = QDoubleSpinBox()
        self.size_spin.setRange(6.0, 96.0)
        self.size_spin.setValue(float(initial_size))
        self.size_spin.setSingleStep(1.0)
        form.addWidget(self.size_spin)

        self.color_btn = QPushButton("Cor do Texto")
        self.color_btn.setObjectName("secondaryBtn")
        self._update_color_btn()
        self.color_btn.clicked.connect(self._pick_color)
        form.addWidget(self.color_btn)

        self.white_bg_chk = QCheckBox("Fundo branco opaco")
        self.white_bg_chk.setChecked(False)
        if is_new_text:
            form.addWidget(self.white_bg_chk)

        form.addStretch()
        layout.addLayout(form)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton("Aplicar no PDF")
        ok_btn.clicked.connect(self.accept)
        btns.addWidget(cancel_btn)
        btns.addWidget(ok_btn)
        layout.addLayout(btns)

    def _update_color_btn(self):
        r, g, b = self.chosen_color
        self.color_btn.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); color: {'#fff' if (r+g+b)<380 else '#000'}; "
            "border: 1px solid #94a3b8; border-radius: 5px; padding: 5px 10px;"
        )

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(*self.chosen_color), self, "Escolher Cor do Texto")
        if c.isValid():
            self.chosen_color = (c.red(), c.green(), c.blue())
            self._update_color_btn()

    def get_result(self) -> Tuple[str, float, Tuple[int, int, int], bool]:
        return (
            self.text_edit.toPlainText(),
            float(self.size_spin.value()),
            self.chosen_color,
            self.white_bg_chk.isChecked(),
        )


# ======================================================================
# 2. Quadro de Assinatura Digital Desenhada ou Carimbo de Imagem
# ======================================================================
class _SignatureCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(480, 190)
        self.image = QImage(self.size(), QImage.Format.Format_ARGB32)
        self.image.fill(Qt.GlobalColor.transparent)
        self.drawing = False
        self.last_pt = QPoint()
        self.pen_color = QColor(15, 23, 42)
        self.pen_width = 3

    def clear(self):
        self.image.fill(Qt.GlobalColor.transparent)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drawing = True
            self.last_pt = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self.drawing and (event.buttons() & Qt.MouseButton.LeftButton):
            pt = event.position().toPoint()
            painter = QPainter(self.image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            pen = QPen(
                self.pen_color,
                self.pen_width,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(pen)
            painter.drawLine(self.last_pt, pt)
            painter.end()
            self.last_pt = pt
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drawing = False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(255, 255, 255))
        # Linha guia de assinatura
        painter.setPen(QPen(QColor(203, 213, 225), 1, Qt.PenStyle.DashLine))
        painter.drawLine(30, 145, 450, 145)
        painter.drawImage(0, 0, self.image)
        painter.end()

    def get_png_bytes(self) -> bytes:
        from PyQt6.QtCore import QBuffer, QIODevice

        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        self.image.save(buf, "PNG")
        return bytes(buf.data())


class SignatureOrImageDialog(QDialog):
    """Permite desenhar uma assinatura com fundo transparente ou escolher imagem do computador."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Inserir Assinatura Digital ou Imagem")
        self.resize(520, 340)
        self.result_png_bytes: Optional[bytes] = None
        self.result_file_path: Optional[str] = None

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()

        # Aba 1: Desenhar Assinatura
        draw_tab = QWidget()
        d_layout = QVBoxLayout(draw_tab)
        d_layout.addWidget(QLabel("Desenhe sua assinatura ou rubrica abaixo (fundo transparente no PDF):"))
        self.sig_canvas = _SignatureCanvas(self)
        d_layout.addWidget(self.sig_canvas, alignment=Qt.AlignmentFlag.AlignCenter)

        ctrl_row = QHBoxLayout()
        clear_btn = QPushButton("Limpar Traço")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self.sig_canvas.clear)
        ctrl_row.addWidget(clear_btn)

        blue_btn = QPushButton("Caneta Azul")
        blue_btn.setObjectName("secondaryBtn")
        blue_btn.clicked.connect(lambda: setattr(self.sig_canvas, "pen_color", QColor(29, 78, 216)))
        ctrl_row.addWidget(blue_btn)

        black_btn = QPushButton("Caneta Preta")
        black_btn.setObjectName("secondaryBtn")
        black_btn.clicked.connect(lambda: setattr(self.sig_canvas, "pen_color", QColor(15, 23, 42)))
        ctrl_row.addWidget(black_btn)
        ctrl_row.addStretch()
        d_layout.addLayout(ctrl_row)
        self.tabs.addTab(draw_tab, "✍️ Desenhar Assinatura")

        # Aba 2: Escolher Arquivo de Imagem
        img_tab = QWidget()
        i_layout = QVBoxLayout(img_tab)
        i_layout.addWidget(QLabel("Selecione uma imagem (.png, .jpg, .webp) para inserir na página:"))
        file_row = QHBoxLayout()
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("Caminho da imagem ou carimbo...")
        browse_btn = QPushButton("Escolher Imagem...")
        browse_btn.clicked.connect(self._browse_image)
        file_row.addWidget(self.file_edit)
        file_row.addWidget(browse_btn)
        i_layout.addLayout(file_row)
        self.preview_lbl = QLabel("Nenhuma imagem selecionada.")
        self.preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_lbl.setMinimumHeight(140)
        i_layout.addWidget(self.preview_lbl)
        self.tabs.addTab(img_tab, "🖼️ Imagem / Carimbo do Computador")

        layout.addWidget(self.tabs)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton("Inserir no PDF")
        ok_btn.clicked.connect(self._on_confirm)
        btns.addWidget(cancel_btn)
        btns.addWidget(ok_btn)
        layout.addLayout(btns)

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Imagem ou Assinatura",
            "",
            "Imagens (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if path:
            self.file_edit.setText(path)
            pix = QPixmap(path)
            if not pix.isNull():
                self.preview_lbl.setPixmap(
                    pix.scaled(320, 140, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                )

    def _on_confirm(self):
        if self.tabs.currentIndex() == 0:
            self.result_png_bytes = self.sig_canvas.get_png_bytes()
            self.result_file_path = None
            self.accept()
        else:
            p = self.file_edit.text().strip()
            if not p or not os.path.exists(p):
                QMessageBox.warning(self, "Aviso", "Escolha um arquivo de imagem válido.")
                return
            self.result_file_path = p
            self.result_png_bytes = None
            self.accept()


# ======================================================================
# 3. Diálogo Visualizador de Texto Extraído / OCR (Copiar ou Salvar)
# ======================================================================
class TextViewerDialog(QDialog):
    def __init__(self, parent=None, title: str = "Texto Extraído do PDF", text: str = ""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(680, 520)

        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel("Você pode editar, copiar qualquer trecho (Ctrl+C) ou exportar o texto abaixo:")
        )

        self.editor = QPlainTextEdit()
        self.editor.setPlainText(text)
        layout.addWidget(self.editor)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("📋 Copiar Tudo para Área de Transferência")
        copy_btn.clicked.connect(self._copy_all)
        btn_row.addWidget(copy_btn)

        save_txt_btn = QPushButton("💾 Salvar como .TXT")
        save_txt_btn.setObjectName("secondaryBtn")
        save_txt_btn.clicked.connect(self._save_txt)
        btn_row.addWidget(save_txt_btn)

        save_docx_btn = QPushButton("📘 Salvar como Word (.docx)")
        save_docx_btn.setObjectName("secondaryBtn")
        save_docx_btn.clicked.connect(self._save_docx)
        btn_row.addWidget(save_docx_btn)

        btn_row.addStretch()
        close_btn = QPushButton("Fechar")
        close_btn.setObjectName("secondaryBtn")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _copy_all(self):
        QApplication.clipboard().setText(self.editor.toPlainText())
        QMessageBox.information(self, "Copiado", "Todo o texto foi copiado para a área de transferência!")

    def _save_txt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Salvar Texto", "texto_extraido.txt", "Arquivo de Texto (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
            QMessageBox.information(self, "Salvo", f"Arquivo salvo em:\n{path}")

    def _save_docx(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar como Word", "texto_extraido.docx", "Documento Word (*.docx)"
        )
        if path:
            from docx import Document

            doc = Document()
            for para in self.editor.toPlainText().split("\n\n"):
                if para.strip():
                    doc.add_paragraph(para.strip())
            doc.save(path)
            QMessageBox.information(self, "Salvo", f"Documento Word salvo em:\n{path}")


# ======================================================================
# 4. Diálogo para Juntar Vários PDFs (Merge)
# ======================================================================
class MergePDFDialog(QDialog):
    def __init__(self, parent=None, initial_files: Optional[List[str]] = None):
        super().__init__(parent)
        self.setWindowTitle("Juntar Arquivos PDF (Merge)")
        self.resize(560, 400)
        self.merged_output_path: Optional[str] = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Adicione os arquivos PDF e organize na ordem em que deseja juntá-los:"))

        self.list_widget = QListWidget()
        if initial_files:
            for f in initial_files:
                if f and os.path.exists(f):
                    self.list_widget.addItem(f)
        layout.addWidget(self.list_widget)

        side_btns = QHBoxLayout()
        add_btn = QPushButton("➕ Adicionar PDFs...")
        add_btn.clicked.connect(self._add_files)
        up_btn = QPushButton("⬆️ Subir")
        up_btn.setObjectName("secondaryBtn")
        up_btn.clicked.connect(self._move_up)
        down_btn = QPushButton("⬇️ Descer")
        down_btn.setObjectName("secondaryBtn")
        down_btn.clicked.connect(self._move_down)
        rem_btn = QPushButton("🗑️ Remover")
        rem_btn.setObjectName("secondaryBtn")
        rem_btn.clicked.connect(self._remove_selected)

        side_btns.addWidget(add_btn)
        side_btns.addWidget(up_btn)
        side_btns.addWidget(down_btn)
        side_btns.addWidget(rem_btn)
        side_btns.addStretch()
        layout.addLayout(side_btns)

        bottom = QHBoxLayout()
        bottom.addStretch()
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        merge_btn = QPushButton("🔗 Juntar e Salvar PDF Único")
        merge_btn.clicked.connect(self._do_merge)
        bottom.addWidget(cancel_btn)
        bottom.addWidget(merge_btn)
        layout.addLayout(bottom)

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Selecionar PDFs", "", "Arquivos PDF (*.pdf)")
        for f in files:
            self.list_widget.addItem(f)

    def _move_up(self):
        row = self.list_widget.currentRow()
        if row > 0:
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row - 1, item)
            self.list_widget.setCurrentRow(row - 1)

    def _move_down(self):
        row = self.list_widget.currentRow()
        if 0 <= row < self.list_widget.count() - 1:
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row + 1, item)
            self.list_widget.setCurrentRow(row + 1)

    def _remove_selected(self):
        row = self.list_widget.currentRow()
        if row >= 0:
            self.list_widget.takeItem(row)

    def _do_merge(self):
        count = self.list_widget.count()
        if count < 2:
            QMessageBox.warning(self, "Aviso", "Adicione pelo menos 2 arquivos PDF para juntar.")
            return
        files = [self.list_widget.item(i).text() for i in range(count)]
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar PDF Unificado", "PDF_Unificado.pdf", "Arquivos PDF (*.pdf)"
        )
        if not out_path:
            return
        try:
            PDFDocumentEngine.merge_pdfs(files, out_path)
            self.merged_output_path = out_path
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Juntar PDFs", str(e))


# ======================================================================
# 5. Diálogo para Dividir / Extrair Páginas de um PDF (Split)
# ======================================================================
class SplitPDFDialog(QDialog):
    def __init__(self, parent=None, initial_pdf: Optional[str] = None, total_pages: int = 1):
        super().__init__(parent)
        self.setWindowTitle("Dividir PDF / Extrair Páginas")
        self.resize(500, 290)
        self.output_path: Optional[str] = None

        layout = QVBoxLayout(self)

        file_row = QHBoxLayout()
        self.file_edit = QLineEdit(initial_pdf or "")
        self.file_edit.setPlaceholderText("Selecione o arquivo PDF...")
        browse_btn = QPushButton("Escolher PDF...")
        browse_btn.setObjectName("secondaryBtn")
        browse_btn.clicked.connect(self._browse_pdf)
        file_row.addWidget(self.file_edit)
        file_row.addWidget(browse_btn)
        layout.addLayout(file_row)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems([
            "Extrair intervalo de páginas em um novo PDF (ex: 1-3, 5, 8-10)",
            "Separar cada página em um arquivo PDF individual",
        ])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_change)
        layout.addWidget(QLabel("Modo de divisão:"))
        layout.addWidget(self.mode_combo)

        self.range_label = QLabel(f"Intervalo de páginas (1 até {max(1, total_pages)}):")
        self.range_edit = QLineEdit(f"1-{max(1, total_pages)}")
        layout.addWidget(self.range_label)
        layout.addWidget(self.range_edit)

        layout.addStretch()
        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        exec_btn = QPushButton("✂️ Dividir / Extrair Agora")
        exec_btn.clicked.connect(self._do_split)
        btns.addWidget(cancel_btn)
        btns.addWidget(exec_btn)
        layout.addLayout(btns)

    def _browse_pdf(self):
        p, _ = QFileDialog.getOpenFileName(self, "Escolher PDF", "", "Arquivos PDF (*.pdf)")
        if p:
            self.file_edit.setText(p)

    def _on_mode_change(self, idx: int):
        is_range = idx == 0
        self.range_label.setVisible(is_range)
        self.range_edit.setVisible(is_range)

    def _do_split(self):
        src = self.file_edit.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Aviso", "Selecione um arquivo PDF válido.")
            return
        try:
            if self.mode_combo.currentIndex() == 0:
                out_file, _ = QFileDialog.getSaveFileName(
                    self, "Salvar Páginas Extraídas", "Paginas_Extraidas.pdf", "Arquivos PDF (*.pdf)"
                )
                if not out_file:
                    return
                PDFDocumentEngine.split_pdf_ranges(src, self.range_edit.text(), out_file)
                self.output_path = out_file
                QMessageBox.information(self, "Sucesso", f"Páginas extraídas salvas em:\n{out_file}")
                self.accept()
            else:
                out_dir = QFileDialog.getExistingDirectory(self, "Escolher Pasta para Salvar as Páginas")
                if not out_dir:
                    return
                created = PDFDocumentEngine.split_pdf_all_pages(src, out_dir)
                QMessageBox.information(
                    self,
                    "Sucesso",
                    f"{len(created)} páginas foram salvas individualmente na pasta:\n{out_dir}",
                )
                self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Dividir PDF", str(e))


# ======================================================================
# 6. Central Completa de Conversões de Mercado (De / Para)
# ======================================================================
class _ConversionWorker(QThread):
    progress = pyqtSignal(str)
    finished_ok = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, mode_key: str, input_files: List[str], target_path: str, use_ocr: bool = True):
        super().__init__()
        self.mode_key = mode_key
        self.input_files = input_files
        self.target_path = target_path
        self.use_ocr = use_ocr

    def run(self):
        try:
            src = self.input_files[0]
            self.progress.emit(f"Convertendo {os.path.basename(src)}...")

            if self.mode_key == "pdf_to_word":
                res = DocumentConverter.pdf_to_word(src, self.target_path, use_ocr_if_scanned=self.use_ocr)
            elif self.mode_key == "word_to_pdf":
                res = DocumentConverter.word_to_pdf(src, self.target_path)
            elif self.mode_key == "pdf_to_excel":
                res = DocumentConverter.pdf_to_excel(src, self.target_path)
            elif self.mode_key == "excel_to_pdf":
                res = DocumentConverter.excel_to_pdf(src, self.target_path)
            elif self.mode_key == "pdf_to_pptx":
                res = DocumentConverter.pdf_to_pptx(src, self.target_path)
            elif self.mode_key == "pptx_to_pdf":
                res = DocumentConverter.pptx_to_pdf(src, self.target_path)
            elif self.mode_key == "pdf_to_images":
                files = DocumentConverter.pdf_to_images(src, self.target_path, fmt="png", dpi=200)
                res = f"{len(files)} imagens salvas em: {self.target_path}"
            elif self.mode_key == "images_to_pdf":
                res = DocumentConverter.images_to_pdf(self.input_files, self.target_path, fit_a4=True)
            elif self.mode_key == "pdf_to_txt":
                ext = os.path.splitext(self.target_path)[1].lstrip(".") or "txt"
                res = DocumentConverter.pdf_to_text_format(src, self.target_path, fmt=ext)
            elif self.mode_key == "txt_to_pdf":
                res = DocumentConverter.text_or_html_or_md_to_pdf(src, self.target_path)
            else:
                raise ValueError("Modo de conversão desconhecido.")

            self.finished_ok.emit(res)
        except Exception as e:
            self.failed.emit(str(e))


class ConversionCenterDialog(QDialog):
    """Central unificada para converter PDF <-> Word, Excel, PowerPoint, Imagens e Textos."""

    MODES = [
        ("pdf_to_word", "📘 PDF  ➔  Word Editável (.docx)", "Arquivos PDF (*.pdf)", ".docx"),
        ("word_to_pdf", "📕 Word (.docx / .doc)  ➔  PDF", "Documentos Word (*.docx *.doc *.rtf)", ".pdf"),
        ("pdf_to_excel", "📗 PDF  ➔  Excel (.xlsx / .csv)", "Arquivos PDF (*.pdf)", ".xlsx"),
        ("excel_to_pdf", "📕 Excel (.xlsx / .csv)  ➔  PDF", "Planilhas (*.xlsx *.csv)", ".pdf"),
        ("pdf_to_pptx", "📙 PDF  ➔  PowerPoint (.pptx)", "Arquivos PDF (*.pdf)", ".pptx"),
        ("pptx_to_pdf", "📕 PowerPoint (.pptx)  ➔  PDF", "Apresentações (*.pptx)", ".pdf"),
        ("pdf_to_images", "🖼️ PDF  ➔  Imagens de Alta Resolução (.png)", "Arquivos PDF (*.pdf)", "DIR"),
        (
            "images_to_pdf",
            "📕 Imagens (.png / .jpg / .webp)  ➔  PDF Único",
            "Imagens (*.png *.jpg *.jpeg *.webp *.bmp *.tiff)",
            ".pdf",
        ),
        ("pdf_to_txt", "📝 PDF  ➔  Texto / HTML / Markdown (.txt / .html / .md)", "Arquivos PDF (*.pdf)", ".txt"),
        ("txt_to_pdf", "📕 Texto / HTML / Markdown  ➔  PDF", "Textos (*.txt *.html *.htm *.md)", ".pdf"),
    ]

    def __init__(self, parent=None, default_mode: str = "pdf_to_word", initial_file: Optional[str] = None):
        super().__init__(parent)
        self.setWindowTitle("Central de Conversões — MyPDF Studio")
        self.resize(600, 390)
        self.selected_files: List[str] = [initial_file] if initial_file and os.path.exists(initial_file) else []
        self.converted_result_path: Optional[str] = None
        self._worker: Optional[_ConversionWorker] = None

        layout = QVBoxLayout(self)

        grp = QGroupBox("1. Escolha o Tipo de Conversão")
        g_layout = QVBoxLayout(grp)
        self.mode_combo = QComboBox()
        default_idx = 0
        for idx, (m_key, label, _, _) in enumerate(self.MODES):
            self.mode_combo.addItem(label, m_key)
            if m_key == default_mode:
                default_idx = idx
        self.mode_combo.setCurrentIndex(default_idx)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        g_layout.addWidget(self.mode_combo)

        self.ocr_chk = QCheckBox(
            "Usar OCR automático se o PDF for escaneado (reconhecer texto de imagens)"
        )
        self.ocr_chk.setChecked(True)
        g_layout.addWidget(self.ocr_chk)
        layout.addWidget(grp)

        file_grp = QGroupBox("2. Arquivo(s) de Origem")
        f_layout = QHBoxLayout(file_grp)
        self.src_edit = QLineEdit(", ".join(self.selected_files))
        self.src_edit.setPlaceholderText("Selecione o(s) arquivo(s) para converter...")
        browse_btn = QPushButton("Selecionar Arquivo(s)...")
        browse_btn.clicked.connect(self._browse_source)
        f_layout.addWidget(self.src_edit)
        f_layout.addWidget(browse_btn)
        layout.addWidget(file_grp)

        self.status_lbl = QLabel("Pronto para converter.")
        layout.addWidget(self.status_lbl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Fechar")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        self.convert_btn = QPushButton("🔄 Converter Agora")
        self.convert_btn.clicked.connect(self._start_conversion)
        btns.addWidget(cancel_btn)
        btns.addWidget(self.convert_btn)
        layout.addLayout(btns)

        self._on_mode_changed()

    def _current_mode_tuple(self):
        idx = self.mode_combo.currentIndex()
        return self.MODES[idx]

    def _on_mode_changed(self):
        m_key, _, _, _ = self._current_mode_tuple()
        self.ocr_chk.setVisible(m_key == "pdf_to_word")

    def _browse_source(self):
        m_key, _, file_filter, _ = self._current_mode_tuple()
        if m_key == "images_to_pdf":
            files, _ = QFileDialog.getOpenFileNames(self, "Selecionar Imagens", "", file_filter)
            if files:
                self.selected_files = files
                self.src_edit.setText("; ".join(files))
        else:
            f, _ = QFileDialog.getOpenFileName(self, "Selecionar Arquivo", "", file_filter)
            if f:
                self.selected_files = [f]
                self.src_edit.setText(f)

    def _start_conversion(self):
        raw_txt = self.src_edit.text().strip()
        if not self.selected_files and raw_txt:
            self.selected_files = [p.strip() for p in raw_txt.split(";") if os.path.exists(p.strip())]

        if not self.selected_files or not os.path.exists(self.selected_files[0]):
            QMessageBox.warning(self, "Aviso", "Selecione um arquivo de origem válido primeiro.")
            return

        m_key, _, _, target_ext = self._current_mode_tuple()
        first_src = self.selected_files[0]
        base_no_ext = os.path.splitext(first_src)[0]

        if target_ext == "DIR":
            target_path = QFileDialog.getExistingDirectory(
                self, "Escolher Pasta para Salvar as Imagens", os.path.dirname(first_src)
            )
        elif m_key == "pdf_to_excel":
            target_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Planilha Convertida",
                base_no_ext + ".xlsx",
                "Excel (*.xlsx);;CSV Separado por Ponto-e-Vírgula (*.csv)",
            )
        elif m_key == "pdf_to_txt":
            target_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Texto / HTML / Markdown",
                base_no_ext + ".txt",
                "Texto (*.txt);;Página HTML (*.html);;Markdown (*.md)",
            )
        else:
            target_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Arquivo Convertido",
                base_no_ext + target_ext,
                f"Arquivo (*{target_ext})",
            )

        if not target_path:
            return

        self.convert_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.status_lbl.setText("Processando conversão... aguarde.")

        self._worker = _ConversionWorker(
            m_key, self.selected_files, target_path, use_ocr=self.ocr_chk.isChecked()
        )
        self._worker.progress.connect(self.status_lbl.setText)
        self._worker.finished_ok.connect(self._on_success)
        self._worker.failed.connect(self._on_error)
        self._worker.start()

    def _on_success(self, result_path: str):
        self.progress_bar.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.converted_result_path = result_path
        self.status_lbl.setText(f"Concluído: {result_path}")

        msg = QMessageBox(self)
        msg.setWindowTitle("Conversão Concluída!")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(f"Conversão realizada com sucesso!\n\nResultado:\n{result_path}")
        open_btn = msg.addButton("Abrir Arquivo / Pasta", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("Fechar", QMessageBox.ButtonRole.RejectRole)
        msg.exec()

        if msg.clickedButton() == open_btn:
            try:
                if os.path.exists(result_path):
                    os.startfile(result_path)
            except Exception:
                pass
        self.accept()

    def _on_error(self, err_msg: str):
        self.progress_bar.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.status_lbl.setText("Erro na conversão.")
        QMessageBox.critical(self, "Erro na Conversão", f"Não foi possível concluir a conversão:\n{err_msg}")
