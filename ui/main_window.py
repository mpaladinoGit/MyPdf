"""
MyPDF Studio - Janela Principal (Home Hub + Barra de Ferramentas Completa + Multi-Abas)
"""

from __future__ import annotations
import os
import sys
from typing import Optional, List
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import (
    QIcon,
    QPixmap,
    QAction,
    QActionGroup,
    QKeySequence,
    QGuiApplication,
)
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QTabWidget,
    QToolBar,
    QToolButton,
    QPushButton,
    QLabel,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QLineEdit,
    QStatusBar,
    QFrame,
    QScrollArea,
)

from core import __version__, __app_name__, get_app_base_dir
from core.pdf_engine import PDFDocumentEngine
from core.converter import DocumentConverter
from core.win_integration import (
    register_pdf_association,
    is_pdf_registered,
    create_windows_shortcuts,
    get_app_executable_and_icon,
)
from ui.theme import DARK_STYLE, LIGHT_STYLE
from ui.pdf_tab import PDFDocumentTab
from ui.dialogs import (
    TextViewerDialog,
    MergePDFDialog,
    SplitPDFDialog,
    ConversionCenterDialog,
)


class MyPDFMainWindow(QMainWindow):
    def __init__(self, initial_files: Optional[List[str]] = None):
        super().__init__()
        self.setWindowTitle(f"{__app_name__} v{__version__} — Leitor, Editor, OCR e Conversor de PDF")
        self.resize(1320, 840)
        self.setAcceptDrops(True)
        self.dark_mode = True

        base_dir = get_app_base_dir()
        self.logo_png_path = os.path.join(base_dir, "assets", "logo.png")
        self.logo_ico_path = os.path.join(base_dir, "assets", "logo.ico")
        if os.path.exists(self.logo_ico_path):
            self.setWindowIcon(QIcon(self.logo_ico_path))

        self.setStyleSheet(DARK_STYLE)
        self._build_toolbars()
        self._build_central_tabs()
        self._build_statusbar()

        if initial_files:
            for f in initial_files:
                if f and os.path.exists(f):
                    self.open_any_file(f)

    # ------------------------------------------------------------------
    # Barra de Ferramentas Superior (Estilo Mercado)
    # ------------------------------------------------------------------
    def _build_toolbars(self):
        # Barra 1: Arquivo, Modo de Edição, OCR e Conversões Rápidas
        tb1 = QToolBar("Principal")
        tb1.setMovable(False)
        tb1.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb1)

        act_open = QAction("📂 Abrir PDF", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self.action_open_file)
        tb1.addAction(act_open)

        act_new = QAction("📄 Novo", self)
        act_new.setShortcut(QKeySequence.StandardKey.New)
        act_new.triggered.connect(self.action_new_blank_pdf)
        tb1.addAction(act_new)

        act_save = QAction("💾 Salvar", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self.action_save_current)
        tb1.addAction(act_save)

        act_save_as = QAction("💾 Salvar Como", self)
        act_save_as.triggered.connect(self.action_save_as)
        tb1.addAction(act_save_as)

        tb1.addSeparator()

        act_undo = QAction("↩️ Desfazer", self)
        act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        act_undo.triggered.connect(self.action_undo)
        tb1.addAction(act_undo)

        act_redo = QAction("↪️ Refazer", self)
        act_redo.setShortcut(QKeySequence.StandardKey.Redo)
        act_redo.triggered.connect(self.action_redo)
        tb1.addAction(act_redo)

        tb1.addSeparator()

        # Grupo de Ferramentas Interativas do Mouse
        self.tool_group = QActionGroup(self)
        self.tool_group.setExclusive(True)

        self.act_mode_select = QAction("🖱️ Selecionar / Copiar", self)
        self.act_mode_select.setCheckable(True)
        self.act_mode_select.setChecked(True)
        self.act_mode_select.triggered.connect(lambda: self._set_canvas_tool("select"))
        self.tool_group.addAction(self.act_mode_select)
        tb1.addAction(self.act_mode_select)

        self.act_mode_edit_txt = QAction("✏️ Editar Texto", self)
        self.act_mode_edit_txt.setCheckable(True)
        self.act_mode_edit_txt.triggered.connect(lambda: self._set_canvas_tool("edit_text"))
        self.tool_group.addAction(self.act_mode_edit_txt)
        tb1.addAction(self.act_mode_edit_txt)

        self.act_mode_add_txt = QAction("➕ Novo Texto", self)
        self.act_mode_add_txt.setCheckable(True)
        self.act_mode_add_txt.triggered.connect(lambda: self._set_canvas_tool("add_text"))
        self.tool_group.addAction(self.act_mode_add_txt)
        tb1.addAction(self.act_mode_add_txt)

        self.act_mode_hl = QAction("🖍️ Marca-Texto", self)
        self.act_mode_hl.setCheckable(True)
        self.act_mode_hl.triggered.connect(lambda: self._set_canvas_tool("highlight"))
        self.tool_group.addAction(self.act_mode_hl)
        tb1.addAction(self.act_mode_hl)

        self.act_mode_redact = QAction("⬛ Tarja Preta", self)
        self.act_mode_redact.setCheckable(True)
        self.act_mode_redact.triggered.connect(lambda: self._set_canvas_tool("redact"))
        self.tool_group.addAction(self.act_mode_redact)
        tb1.addAction(self.act_mode_redact)

        self.act_mode_draw = QAction("🖊️ Desenhar", self)
        self.act_mode_draw.setCheckable(True)
        self.act_mode_draw.triggered.connect(lambda: self._set_canvas_tool("draw"))
        self.tool_group.addAction(self.act_mode_draw)
        tb1.addAction(self.act_mode_draw)

        self.act_mode_sig = QAction("✍️ Assinar / Imagem", self)
        self.act_mode_sig.setCheckable(True)
        self.act_mode_sig.triggered.connect(lambda: self._set_canvas_tool("signature"))
        self.tool_group.addAction(self.act_mode_sig)
        tb1.addAction(self.act_mode_sig)

        # Barra 2: Extração, OCR, Páginas, Conversões e Integração Windows
        self.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        tb2 = QToolBar("Ferramentas e Conversão")
        tb2.setMovable(False)
        tb2.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb2)

        act_extract_all = QAction("📋 Extrair Texto", self)
        act_extract_all.triggered.connect(self.action_extract_all_text)
        tb2.addAction(act_extract_all)

        act_ocr_page = QAction("🔍 OCR Página", self)
        act_ocr_page.triggered.connect(self.action_ocr_current_page)
        tb2.addAction(act_ocr_page)

        act_ocr_doc = QAction("⚡ OCR PDF Todo", self)
        act_ocr_doc.triggered.connect(self.action_ocr_all_pages)
        tb2.addAction(act_ocr_doc)

        tb2.addSeparator()

        act_rot = QAction("🔄 Girar", self)
        act_rot.triggered.connect(self.action_rotate_current_page)
        tb2.addAction(act_rot)

        act_wm = QAction("💧 Marca d'Água", self)
        act_wm.triggered.connect(self.action_add_watermark)
        tb2.addAction(act_wm)

        act_pnum = QAction("🔢 Numerar", self)
        act_pnum.triggered.connect(self.action_add_page_numbers)
        tb2.addAction(act_pnum)

        act_merge = QAction("🔗 Juntar", self)
        act_merge.triggered.connect(self.action_merge_pdfs)
        tb2.addAction(act_merge)

        act_split = QAction("✂️ Dividir", self)
        act_split.triggered.connect(self.action_split_pdf)
        tb2.addAction(act_split)

        act_compress = QAction("🗜️ Comprimir", self)
        act_compress.triggered.connect(self.action_compress_pdf)
        tb2.addAction(act_compress)

        act_pass = QAction("🔒 Senha", self)
        act_pass.triggered.connect(self.action_protect_pdf)
        tb2.addAction(act_pass)

        tb2.addSeparator()

        act_to_word = QAction("📘 PDF➔Word", self)
        act_to_word.triggered.connect(lambda: self.open_conversion_center("pdf_to_word"))
        tb2.addAction(act_to_word)

        act_word_to_pdf = QAction("📕 Word➔PDF", self)
        act_word_to_pdf.triggered.connect(lambda: self.open_conversion_center("word_to_pdf"))
        tb2.addAction(act_word_to_pdf)

        act_conv_all = QAction("🔄 Mais Conversões", self)
        act_conv_all.triggered.connect(lambda: self.open_conversion_center("pdf_to_word"))
        tb2.addAction(act_conv_all)

        tb2.addSeparator()

        act_win_assoc = QAction("🪟 Associar .PDF", self)
        act_win_assoc.triggered.connect(self.action_register_windows_association)
        tb2.addAction(act_win_assoc)

        act_theme = QAction("🌗 Tema", self)
        act_theme.triggered.connect(self.toggle_theme)
        tb2.addAction(act_theme)

        # Atalho Ctrl+F global para focar a busca na aba atual
        act_find = QAction("Buscar", self)
        act_find.setShortcut(QKeySequence.StandardKey.Find)
        act_find.triggered.connect(self.action_focus_search)
        self.addAction(act_find)

    # ------------------------------------------------------------------
    # Área Central Multi-Abas + Tela Inicial (Home Hub)
    # ------------------------------------------------------------------
    def _build_central_tabs(self):
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._on_tab_close_requested)
        self.tabs.currentChanged.connect(self._on_active_tab_changed)

        # Aba 0: Início (Home Hub de Ferramentas de Mercado)
        self.home_widget = self._create_home_hub_widget()
        self.tabs.addTab(self.home_widget, "🏠 Início — Ferramentas")
        # Oculta o botão de fechar na aba Início
        self.tabs.tabBar().setTabButton(0, self.tabs.tabBar().ButtonPosition.RightSide, None)

        self.setCentralWidget(self.tabs)

    def _create_home_hub_widget(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(36, 28, 36, 28)
        layout.setSpacing(22)

        # Cabeçalho com Logo e Boas-Vindas
        header = QFrame()
        header.setObjectName("homeHeader")
        header.setStyleSheet(
            "QFrame#homeHeader { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1e293b, stop:1 #0f172a); "
            "border: 1px solid #334155; border-radius: 14px; padding: 18px; } "
            "QFrame#homeHeader QLabel { border: none; background: transparent; }"
        )
        h_layout = QHBoxLayout(header)
        if os.path.exists(self.logo_png_path):
            logo_lbl = QLabel()
            pix = QPixmap(self.logo_png_path).scaled(
                84, 84, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
            h_layout.addWidget(logo_lbl)

        title_box = QVBoxLayout()
        t_lbl = QLabel("MyPDF Studio")
        t_lbl.setStyleSheet("font-size: 26px; font-weight: 800; color: #f8fafc;")
        sub_lbl = QLabel(
            "Leitor de Alta Velocidade • Seleção e Cópia de Texto • Editor Direto de PDF • OCR para Scans • Conversor Word / Excel / PowerPoint / Imagens"
        )
        sub_lbl.setStyleSheet("font-size: 13px; color: #94a3b8;")
        sub_lbl.setWordWrap(True)
        title_box.addWidget(t_lbl)
        title_box.addWidget(sub_lbl)
        h_layout.addLayout(title_box, 1)

        quick_open_btn = QPushButton("📂 Abrir Arquivo PDF...")
        quick_open_btn.setStyleSheet(
            "background-color: #dc2626; color: white; font-size: 14px; font-weight: bold; "
            "padding: 12px 22px; border-radius: 8px;"
        )
        quick_open_btn.clicked.connect(self.action_open_file)
        h_layout.addWidget(quick_open_btn)
        layout.addWidget(header)

        # Grade de Cartões das Ferramentas Mais Utilizadas do Mercado
        sec_lbl = QLabel("⚡ Ferramentas Mais Usadas (Clique para Iniciar ou Arraste um Arquivo Aqui)")
        sec_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #e2e8f0;")
        layout.addWidget(sec_lbl)

        grid = QGridLayout()
        grid.setSpacing(14)

        cards = [
            (
                "📂 Ler e Copiar Texto de PDF",
                "Abra qualquer PDF, selecione trechos com o mouse (Ctrl+C), busque palavras e extraia texto.",
                "#2563eb",
                self.action_open_file,
            ),
            (
                "✏️ Editar Texto e Assinar PDF",
                "Altere textos existentes da página, adicione textos novos, marca-texto, tarja preta ou assinatura.",
                "#dc2626",
                self._home_open_for_edit,
            ),
            (
                "📘 PDF para Word (.docx)",
                "Converta PDFs em documentos Word editáveis mantendo formatação, tabelas e imagens.",
                "#1d4ed8",
                lambda: self.open_conversion_center("pdf_to_word"),
            ),
            (
                "📕 Word (.docx) para PDF",
                "Transforme contratos, relatórios e textos do Word em PDF com fidelidade profissional.",
                "#b91c1c",
                lambda: self.open_conversion_center("word_to_pdf"),
            ),
            (
                "📗 PDF para Excel (.xlsx)",
                "Extraia tabelas, faturas e demonstrativos financeiros de PDFs direto para planilhas Excel.",
                "#15803d",
                lambda: self.open_conversion_center("pdf_to_excel"),
            ),
            (
                "📙 PDF ↔ PowerPoint (.pptx)",
                "Converta páginas de PDF em slides de apresentação ou transforme slides em PDF.",
                "#c2410c",
                lambda: self.open_conversion_center("pdf_to_pptx"),
            ),
            (
                "🖼️ PDF ↔ Imagens (PNG / JPG)",
                "Exporte páginas de PDF como imagens HD ou junte várias fotos/scans em um único PDF.",
                "#7c3aed",
                lambda: self.open_conversion_center("pdf_to_images"),
            ),
            (
                "🔍 OCR — Reconhecer Texto Escaneado",
                "Extraia e torne selecionável o texto de PDFs escaneados ou fotos de documentos.",
                "#d97706",
                self._home_open_for_ocr,
            ),
            (
                "🔗 Juntar PDFs (Merge)",
                "Combine vários arquivos PDF em um único documento na ordem que você escolher.",
                "#0284c7",
                self.action_merge_pdfs,
            ),
            (
                "✂️ Dividir / Extrair Páginas (Split)",
                "Extraia páginas específicas para um novo PDF ou separe cada página individualmente.",
                "#0d9488",
                self.action_split_pdf,
            ),
            (
                "🗜️ Comprimir e Proteger com Senha",
                "Reduza o tamanho em MB de PDFs pesados ou adicione/remova senha de segurança AES-256.",
                "#4f46e5",
                self.action_compress_pdf,
            ),
            (
                "🪟 Associar .PDF ao Windows + Atalhos",
                "Configure o MyPDF Studio como leitor/editor padrão de PDFs e adicione ao botão direito.",
                "#334155",
                self.action_register_windows_association,
            ),
        ]

        for i, (title, desc, accent, callback) in enumerate(cards):
            row, col = divmod(i, 4)
            card = self._build_tool_card(title, desc, accent, callback)
            grid.addWidget(card, row, col)

        layout.addLayout(grid)
        layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _build_tool_card(self, title: str, desc: str, accent_hex: str, callback) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ background-color: #1e293b; border: 1px solid #334155; "
            f"border-left: 5px solid {accent_hex}; border-radius: 10px; padding: 12px; }}"
            f"QFrame:hover {{ border: 1px solid {accent_hex}; background-color: #263349; }}"
        )
        v = QVBoxLayout(card)
        v.setSpacing(6)
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #f8fafc; border: none;")
        d_lbl = QLabel(desc)
        d_lbl.setWordWrap(True)
        d_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; border: none;")
        btn = QPushButton("Abrir Ferramenta ➔")
        btn.setStyleSheet(
            f"background-color: {accent_hex}; color: white; font-weight: 600; "
            "padding: 6px 10px; border-radius: 6px;"
        )
        btn.clicked.connect(callback)
        v.addWidget(t_lbl)
        v.addWidget(d_lbl, 1)
        v.addWidget(btn)
        return card

    def _build_statusbar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        assoc_status = (
            "Associado ao Windows (.pdf)" if is_pdf_registered() else "Clique em 'Associar .PDF no Windows' para tornar padrão"
        )
        self.status_bar.showMessage(f"Pronto | {assoc_status}")

    # ------------------------------------------------------------------
    # Gerenciamento de Abas de Documentos
    # ------------------------------------------------------------------
    def _current_pdf_tab(self) -> Optional[PDFDocumentTab]:
        w = self.tabs.currentWidget()
        return w if isinstance(w, PDFDocumentTab) else None

    def open_pdf_in_tab(self, file_path: str) -> Optional[PDFDocumentTab]:
        abs_p = os.path.abspath(file_path)
        # Se já estiver aberto em alguma aba, foca nela
        for i in range(1, self.tabs.count()):
            w = self.tabs.widget(i)
            if isinstance(w, PDFDocumentTab) and w.engine.file_path == abs_p:
                self.tabs.setCurrentIndex(i)
                return w

        tab = PDFDocumentTab(parent=self)
        if not tab.load_file(abs_p):
            return None

        tab.status_changed.connect(self.status_bar.showMessage)
        tab.title_changed.connect(lambda new_t, t=tab: self._update_tab_title(t, new_t))

        idx = self.tabs.addTab(tab, tab.get_tab_title())
        self.tabs.setCurrentIndex(idx)
        self._sync_tool_mode_to_tab(tab)
        self.status_bar.showMessage(f"Arquivo aberto: {abs_p} ({tab.engine.page_count} páginas)")
        return tab

    def open_any_file(self, file_path: str):
        """Abre PDF direto ou oferece conversão automática se for Word/Excel/PPT/Imagem."""
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            self.open_pdf_in_tab(file_path)
            return

        # Se o usuário abriu ou arrastou um .docx, .xlsx, .pptx ou imagem, converte para PDF!
        mode_map = {
            ".docx": "word_to_pdf",
            ".doc": "word_to_pdf",
            ".rtf": "word_to_pdf",
            ".xlsx": "excel_to_pdf",
            ".csv": "excel_to_pdf",
            ".pptx": "pptx_to_pdf",
            ".png": "images_to_pdf",
            ".jpg": "images_to_pdf",
            ".jpeg": "images_to_pdf",
            ".webp": "images_to_pdf",
            ".txt": "txt_to_pdf",
            ".html": "txt_to_pdf",
            ".md": "txt_to_pdf",
        }
        mode = mode_map.get(ext)
        if mode:
            dlg = ConversionCenterDialog(self, default_mode=mode, initial_file=file_path)
            if dlg.exec() and dlg.converted_result_path and dlg.converted_result_path.lower().endswith(".pdf"):
                if os.path.exists(dlg.converted_result_path):
                    self.open_pdf_in_tab(dlg.converted_result_path)

    def _update_tab_title(self, tab: PDFDocumentTab, title: str):
        idx = self.tabs.indexOf(tab)
        if idx >= 0:
            self.tabs.setTabText(idx, title)

    def _on_tab_close_requested(self, idx: int):
        if idx == 0:
            return
        w = self.tabs.widget(idx)
        if isinstance(w, PDFDocumentTab) and w.engine.is_modified:
            ans = QMessageBox.question(
                self,
                "Salvar Alterações?",
                f"O documento '{w.get_tab_title()}' possui alterações não salvas.\nDeseja salvar antes de fechar?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
                | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                return
            if ans == QMessageBox.StandardButton.Yes:
                self.tabs.setCurrentIndex(idx)
                if not self.action_save_current():
                    return
            w.engine.close()
        self.tabs.removeTab(idx)

    def _on_active_tab_changed(self, idx: int):
        tab = self._current_pdf_tab()
        if tab:
            self._sync_tool_mode_to_tab(tab)

    def _set_canvas_tool(self, mode: str):
        tab = self._current_pdf_tab()
        if tab:
            tab.canvas.set_tool_mode(mode)
            mode_names = {
                "select": "Modo Selecionar / Copiar Texto: arraste sobre o texto e pressione Ctrl+C.",
                "edit_text": "Modo Editar Texto do PDF: clique em qualquer linha de texto para alterar seu conteúdo.",
                "add_text": "Modo Adicionar Texto: clique onde deseja inserir um novo texto.",
                "highlight": "Modo Marca-Texto: arraste sobre as palavras para grifar.",
                "redact": "Modo Tarja Preta: arraste sobre dados sensíveis para ocultá-los.",
                "draw": "Modo Desenho Livre: desenhe diretamente sobre a página com o mouse.",
                "signature": "Modo Assinatura / Imagem: clique ou arraste na página para assinar ou inserir imagem.",
            }
            self.status_bar.showMessage(mode_names.get(mode, ""))

    def _sync_tool_mode_to_tab(self, tab: PDFDocumentTab):
        if self.act_mode_edit_txt.isChecked():
            tab.canvas.set_tool_mode("edit_text")
        elif self.act_mode_add_txt.isChecked():
            tab.canvas.set_tool_mode("add_text")
        elif self.act_mode_hl.isChecked():
            tab.canvas.set_tool_mode("highlight")
        elif self.act_mode_redact.isChecked():
            tab.canvas.set_tool_mode("redact")
        elif self.act_mode_draw.isChecked():
            tab.canvas.set_tool_mode("draw")
        elif self.act_mode_sig.isChecked():
            tab.canvas.set_tool_mode("signature")
        else:
            tab.canvas.set_tool_mode("select")

    # ------------------------------------------------------------------
    # Ações da Barra de Ferramentas e Home Hub
    # ------------------------------------------------------------------
    def action_open_file(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Abrir PDF ou Documento para Converter",
            "",
            "Arquivos PDF e Documentos (*.pdf *.docx *.doc *.xlsx *.pptx *.png *.jpg *.txt *.md);;Arquivos PDF (*.pdf);;Todos (*.*)",
        )
        for f in files:
            self.open_any_file(f)

    def _home_open_for_edit(self):
        self.act_mode_edit_txt.setChecked(True)
        self.action_open_file()

    def _home_open_for_ocr(self):
        f, _ = QFileDialog.getOpenFileName(
            self, "Selecionar PDF Escaneado para OCR", "", "Arquivos PDF (*.pdf)"
        )
        if f:
            tab = self.open_pdf_in_tab(f)
            if tab:
                tab.run_ocr_entire_document()

    def action_new_blank_pdf(self):
        tab = PDFDocumentTab(parent=self)
        tab.status_changed.connect(self.status_bar.showMessage)
        tab.title_changed.connect(lambda new_t, t=tab: self._update_tab_title(t, new_t))
        idx = self.tabs.addTab(tab, tab.get_tab_title())
        self.tabs.setCurrentIndex(idx)
        self.status_bar.showMessage("Novo PDF em branco criado.")

    def action_save_current(self) -> bool:
        tab = self._current_pdf_tab()
        if not tab:
            return False
        if not tab.engine.file_path:
            return self.action_save_as()
        try:
            saved = tab.engine.save()
            tab.title_changed.emit(tab.get_tab_title())
            self.status_bar.showMessage(f"Documento salvo com sucesso em: {saved}")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Salvar", str(e))
            return False

    def action_save_as(self) -> bool:
        tab = self._current_pdf_tab()
        if not tab:
            QMessageBox.information(self, "Aviso", "Abra um documento PDF primeiro.")
            return False
        default_name = tab.engine.file_path or "Documento_Editado.pdf"
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar PDF Como", default_name, "Arquivos PDF (*.pdf)"
        )
        if not out_path:
            return False
        try:
            saved = tab.engine.save(out_path)
            tab.title_changed.emit(tab.get_tab_title())
            self.status_bar.showMessage(f"Salvo como: {saved}")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Salvar", str(e))
            return False

    def action_undo(self):
        tab = self._current_pdf_tab()
        if tab and tab.engine.undo():
            tab.refresh_all()
            self.status_bar.showMessage("Ação desfeita (Ctrl+Z).")

    def action_redo(self):
        tab = self._current_pdf_tab()
        if tab and tab.engine.redo():
            tab.refresh_all()
            self.status_bar.showMessage("Ação refeita (Ctrl+Y).")

    def action_focus_search(self):
        tab = self._current_pdf_tab()
        if tab:
            tab.focus_search()

    def action_extract_all_text(self):
        tab = self._current_pdf_tab()
        if not tab:
            QMessageBox.information(self, "Aviso", "Abra um PDF primeiro para extrair o texto.")
            return
        all_txt = tab.engine.get_all_text()
        if not all_txt.replace("-", "").replace("Página", "").strip():
            ans = QMessageBox.question(
                self,
                "PDF Escaneado Detectado",
                "Este PDF não possui texto digital nativo (parece ser escaneado).\nDeseja executar o OCR agora para extrair o texto?",
            )
            if ans == QMessageBox.StandardButton.Yes:
                tab.run_ocr_entire_document()
            return
        dlg = TextViewerDialog(self, title=f"Texto Completo — {tab.get_tab_title()}", text=all_txt)
        dlg.exec()

    def action_ocr_current_page(self):
        tab = self._current_pdf_tab()
        if not tab:
            self._home_open_for_ocr()
            return
        tab.run_ocr_current_page()

    def action_ocr_all_pages(self):
        tab = self._current_pdf_tab()
        if not tab:
            self._home_open_for_ocr()
            return
        tab.run_ocr_entire_document()

    def action_rotate_current_page(self):
        tab = self._current_pdf_tab()
        if not tab:
            return
        tab.engine.rotate_page(tab.canvas.page_index, 90)
        tab.refresh_all()
        self.status_bar.showMessage("Página girada em 90°.")

    def action_add_watermark(self):
        tab = self._current_pdf_tab()
        if not tab:
            QMessageBox.information(self, "Aviso", "Abra um PDF primeiro para aplicar marca d'água.")
            return
        txt, ok = QInputDialog.getText(
            self,
            "Inserir Marca d'Água",
            "Digite o texto da Marca d'Água (ex: CONFIDENCIAL, RASCUNHO, CÓPIA):",
            QLineEdit.EchoMode.Normal,
            "CONFIDENCIAL",
        )
        if ok and txt.strip():
            tab.engine.add_watermark_all_pages(txt.strip())
            tab.refresh_all()
            self.status_bar.showMessage(f"Marca d'água '{txt.strip()}' aplicada em todas as páginas!")

    def action_add_page_numbers(self):
        tab = self._current_pdf_tab()
        if not tab:
            QMessageBox.information(self, "Aviso", "Abra um PDF primeiro para numerar as páginas.")
            return
        tab.engine.add_page_numbers(position="bottom-right")
        tab.refresh_all()
        self.status_bar.showMessage("Numeração de páginas inserida no rodapé de todo o documento!")

    def action_merge_pdfs(self):
        tab = self._current_pdf_tab()
        init_files = [tab.engine.file_path] if (tab and tab.engine.file_path) else []
        dlg = MergePDFDialog(self, initial_files=init_files)
        if dlg.exec() and dlg.merged_output_path:
            self.open_pdf_in_tab(dlg.merged_output_path)

    def action_split_pdf(self):
        tab = self._current_pdf_tab()
        init_pdf = tab.engine.file_path if tab else None
        tot = tab.engine.page_count if tab else 1
        dlg = SplitPDFDialog(self, initial_pdf=init_pdf, total_pages=tot)
        if dlg.exec() and dlg.output_path:
            self.open_pdf_in_tab(dlg.output_path)

    def action_compress_pdf(self):
        tab = self._current_pdf_tab()
        src = tab.engine.file_path if (tab and tab.engine.file_path) else None
        if not src:
            src, _ = QFileDialog.getOpenFileName(
                self, "Selecionar PDF para Comprimir", "", "Arquivos PDF (*.pdf)"
            )
        if not src:
            return
        base, ext = os.path.splitext(src)
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar PDF Comprimido", f"{base}_comprimido{ext}", "Arquivos PDF (*.pdf)"
        )
        if not out_path:
            return
        try:
            before, after = PDFDocumentEngine.compress_pdf(src, out_path)
            saved_pct = max(0.0, (1.0 - (after / max(1, before))) * 100.0)
            QMessageBox.information(
                self,
                "PDF Comprimido e Otimizado",
                f"Arquivo salvo em:\n{out_path}\n\n"
                f"Tamanho original: {before / 1024:.1f} KB\n"
                f"Tamanho otimizado: {after / 1024:.1f} KB ({saved_pct:.1f}% de redução)",
            )
            self.open_pdf_in_tab(out_path)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Comprimir", str(e))

    def action_protect_pdf(self):
        tab = self._current_pdf_tab()
        src = tab.engine.file_path if (tab and tab.engine.file_path) else None
        if not src:
            src, _ = QFileDialog.getOpenFileName(
                self, "Selecionar PDF para Proteger/Desbloquear", "", "Arquivos PDF (*.pdf)"
            )
        if not src:
            return

        choice, ok = QInputDialog.getItem(
            self,
            "Segurança do PDF",
            "Escolha a operação desejada:",
            [
                "🔒 Proteger PDF com Senha (Criptografia AES-256)",
                "🔓 Remover Senha de um PDF Protegido",
            ],
            0,
            False,
        )
        if not ok:
            return

        pw, ok_pw = QInputDialog.getText(
            self,
            "Senha do PDF",
            "Digite a senha:",
            QLineEdit.EchoMode.Password,
        )
        if not ok_pw or not pw:
            return

        base, ext = os.path.splitext(src)
        is_protect = choice.startswith("🔒")
        suffix = "_protegido" if is_protect else "_desbloqueado"
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar PDF", f"{base}{suffix}{ext}", "Arquivos PDF (*.pdf)"
        )
        if not out_path:
            return

        try:
            if is_protect:
                PDFDocumentEngine.protect_pdf(src, out_path, pw)
                QMessageBox.information(self, "Sucesso", f"PDF protegido com senha salvo em:\n{out_path}")
            else:
                PDFDocumentEngine.unlock_pdf(src, out_path, pw)
                QMessageBox.information(self, "Sucesso", f"Senha removida com sucesso!\nSalvo em:\n{out_path}")
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def open_conversion_center(self, default_mode: str = "pdf_to_word"):
        tab = self._current_pdf_tab()
        init_file = tab.engine.file_path if (tab and tab.engine.file_path and "pdf_to_" in default_mode) else None
        dlg = ConversionCenterDialog(self, default_mode=default_mode, initial_file=init_file)
        if dlg.exec() and dlg.converted_result_path:
            if dlg.converted_result_path.lower().endswith(".pdf") and os.path.exists(dlg.converted_result_path):
                self.open_pdf_in_tab(dlg.converted_result_path)

    def action_register_windows_association(self):
        ok, msg = register_pdf_association(open_windows_settings=False)
        base_dir = get_app_base_dir()
        cmd_base, ico_path = get_app_executable_and_icon()
        target_bin = sys.executable if getattr(sys, "frozen", False) else os.path.join(base_dir, "main.py")
        sc_ok, sc_msg = create_windows_shortcuts(target_bin, ico_path, base_dir)

        if ok:
            box = QMessageBox(self)
            box.setWindowTitle("Integração com o Windows Concluída")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(
                f"✅ {msg}\n✅ {sc_msg}\n\n"
                "O que foi configurado no seu Windows:\n"
                "• Associação da extensão .PDF com o ícone oficial do MyPDF Studio\n"
                "• Menu do botão direito em arquivos .PDF ('Abrir com MyPDF Studio' e 'Converter para Word')\n"
                "• Menu do botão direito em arquivos .DOCX ('Converter para PDF com MyPDF Studio')\n"
                "• Atalhos na Área de Trabalho e no Menu Iniciar\n\n"
                "Se o Windows 11 pedir confirmação em 'Aplicativos Padrão', clique no botão abaixo para abrir a tela do Windows."
            )
            win_btn = box.addButton("Abrir Aplicativos Padrão do Windows", QMessageBox.ButtonRole.ActionRole)
            box.addButton("Concluir", QMessageBox.ButtonRole.AcceptRole)
            box.exec()
            if box.clickedButton() == win_btn:
                try:
                    os.startfile("ms-settings:defaultapps")
                except Exception:
                    pass
            self.status_bar.showMessage("Associação de arquivos .PDF ativa no Windows!")
        else:
            QMessageBox.warning(self, "Aviso", msg)

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.setStyleSheet(DARK_STYLE if self.dark_mode else LIGHT_STYLE)

    # ------------------------------------------------------------------
    # Drag & Drop de Arquivos direto do Windows Explorer
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            local_file = url.toLocalFile()
            if local_file and os.path.exists(local_file):
                self.open_any_file(local_file)
