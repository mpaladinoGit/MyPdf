# MyPDF Studio (Windows Desktop)

Leitor de alta velocidade, editor direto de PDF, motor de OCR offline e central completa de conversões para Windows 10/11.

## Principais Funcionalidades

- **Leitura e Cópia de Texto**: Visualizador multi-abas em alta definição (`PyMuPDF`), busca rápida (`Ctrl+F`), seleção de texto com o mouse (`Ctrl+C`) e extração de texto completo.
- **Edição Direta de PDF**:
  - Edição de blocos de texto existentes diretamente na página.
  - Inserção de novos textos, marca-texto, tarja preta (ocultação definitiva de dados) e desenho livre.
  - Assinatura digital desenhada em fundo transparente ou inserção de imagem/carimbo.
  - Marca d'água, numeração automática de páginas, juntar PDFs (*Merge*), dividir/extrair páginas (*Split*), girar, comprimir e proteger/remover senha (`AES-256`).
  - Histórico de Desfazer (`Ctrl+Z`) e Refazer (`Ctrl+Y`).
- **OCR Offline Integrado (`RapidOCR` + `ONNXRuntime`)**: Reconhece textos em páginas escaneadas e imagens, tornando o PDF pesquisável e selecionável com o mouse.
- **Central de Conversões Bidirecionais**:
  - `PDF` ↔ `Word (.docx)`
  - `PDF` ↔ `Excel (.xlsx / .csv)`
  - `PDF` ↔ `PowerPoint (.pptx)`
  - `PDF` ↔ `Imagens (.png, .jpg, .webp, .tiff)`
  - `PDF` ↔ `Texto (.txt), HTML (.html) e Markdown (.md)`
- **Integração Nativa com o Windows**: Associação da extensão `.pdf` no Registro do Windows e atalhos no menu de contexto do botão direito do Windows Explorer.

## Como Executar a partir do Código-Fonte

```bash
pip install -r requirements.txt
python main.py
```

## Como Gerar o Instalador Independente (`.exe`)

1. Gere o pacote autônomo com `PyInstaller`:
   ```bash
   pyinstaller MyPDFStudio.spec
   ```
2. Compile o instalador único com o **Inno Setup 6**:
   ```bash
   ISCC.exe installer_setup.iss
   ```
