# 📝 Conversor ⇄ Markdown (.md) — MarkItDown Web

![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-222222?style=for-the-badge&logo=githubpages&logoColor=white)
![Microsoft Engine](https://img.shields.io/badge/Microsoft%20MarkItDown-0078D4?style=for-the-badge&logo=microsoft&logoColor=white)

Uma aplicação web moderna para conversão rápida de documentos, planilhas e arquivos estruturados para **Markdown (`.md`)** — e, no sentido inverso, de **`.md` para arquivo** (PDF, Word, PowerPoint, Excel, CSV, JSON, XML, HTML, TXT). O projeto é construído em Python e impulsionado pela biblioteca oficial **MarkItDown da Microsoft**, permitindo a geração de textos limpos e preservando a estrutura de tabelas, listas e títulos.

---

## 🚀 Acesse a Aplicação Online

- 🌐 **Aplicação Web (Streamlit):** [Conversor ⇄ Markdown](https://converter-md-jk65fzh9pdegoulqwadwul.streamlit.app)
- 📄 **Landing Page (GitHub Pages):** [Página Oficial do Projeto](https://silvioalbqrq.github.io/converter-md/)

> **Atenção:** o app no Streamlit Cloud pode **dormir após inatividade**. Nesse caso, clique em **“Yes, get this app back up!”**, aguarde o botão, e o cold start (~1 min) antes de enviar arquivos.

---

## 📂 Formatos Suportados

A ferramenta suporta a conversão dos principais formatos de documentos corporativos e estruturados:

| Categoria | Formatos Aceitos |
| :--- | :--- |
| **📄 Documentos** | `.pdf`, `.docx`, `.pptx` |
| **📊 Planilhas & Dados** | `.xlsx`, `.xls`, `.csv`, `.json`, `.xml` |
| **🌐 Web & Texto** | `.html`, `.htm`, `.txt` |
| **📦 Arquivos Compactados** | `.zip` *(extrai e converte o conteúdo interno)* |

### ↩️ Saída a partir de `.md` (modo "Markdown → Arquivo")

Envie um ou mais `.md`, escolha o formato por arquivo e baixe. Conversor em `md_convert.py`
(parser Markdown básico: títulos, parágrafos, listas, tabelas GFM, blocos de código e
negrito/itálico/código/link inline).

| Saída | Observação |
| :--- | :--- |
| `.pdf` | Títulos, listas, tabelas e código (fontes Latin-1; emoji vira `?`) |
| `.docx` | Estilos de título/lista, tabela com grade, links clicáveis |
| `.pptx` | Títulos `#`/`##` viram slides; 1 tabela por slide (texto puro nas células) |
| `.xlsx` / `.xls` | Uma aba por tabela do Markdown (sem tabela: aba única, 1 coluna). `.xls` é o formato legado (máx. 65.536 linhas/aba) |
| `.csv` | Delimitador `;` + BOM UTF-8 (abre direto no Excel pt-BR); usa a primeira tabela do documento (planilhas usam uma aba por tabela) |
| `.json` / `.xml` | Estrutura do documento: títulos, parágrafos, listas, tabelas e blocos de código (texto puro, sem formatação inline) |
| `.html` / `.txt` | Página autônoma com CSS mínimo / texto sem sintaxe Markdown |

> Limites do parser básico: sem títulos Setext (`===`), sem HTML embutido, imagens viram o
> texto alternativo, sem listas aninhadas. Nada é enviado a servidor externo — tudo roda na sessão.

---

## ✨ Funcionalidades Principais

- **Suporte a Múltiplos Arquivos:** Arraste e converta vários documentos simultaneamente.
- **Dois sentidos:** arquivo → `.md` (MarkItDown) e `.md` → arquivo (PDF/DOCX/PPTX/XLSX/XLS/CSV/JSON/XML/HTML/TXT), formato escolhido por arquivo.
- **Preview em Tempo Real:** Visualize o resultado em Markdown diretamente na tela antes de realizar o download.
- **Histórico da Sessão:** Acompanhe na barra lateral os arquivos que já foram convertidos durante o uso.
- **Interface em Dark Mode:** Design escuro padronizado com a identidade visual do GitHub.
- **Zero Instalação Local:** Processamento 100% executado em nuvem via Streamlit Cloud.

---

## 🛠️ Tecnologias Utilizadas

- **[Python](https://www.python.org/):** Linguagem principal do projeto.
- **[Microsoft MarkItDown](https://github.com/microsoft/markitdown):** Engine oficial para extração e parsing de documentos para Markdown.
- **[Streamlit](https://streamlit.io/):** Framework para construção e hospedagem da interface interativa em nuvem.
- **[HTML5 / CSS3]:** Landing page responsiva hospedada no GitHub Pages.

---

## ⚙️ Como Executar o Projeto Localmente

Caso queira rodar a aplicação na sua máquina local:

1. **Clone o repositório:**
   ```bash
   git clone [https://github.com/silvioalbqrq/converter-md.git](https://github.com/silvioalbqrq/converter-md.git)
   cd converter-md
   pip install -r requirements.txt
   streamlit run app.py
```

> O limite de upload (50 MB/arquivo) é aplicado no servidor via `.streamlit/config.toml` (`maxUploadSize = 50`) e conferido de novo no `app.py`.

## 🧪 Testes

```bash
node --check sw.js && python -m py_compile app.py md_convert.py
python scripts/test_dados.py
pip install python-docx python-pptx openpyxl reportlab xlwt   # só para o teste reverso
python scripts/test_conversao_md.py
pip install streamlit && python scripts/test_app_smoke.py   # executa o app.py nos dois modos
# CI (.github/workflows/ci.yml): sintaxe + os tres testes acima
```

## 🗃️ Versão de cache (landing)

A versão aparece em dois pontos: `<meta name="asset-v">` no `index.html` e `VERSION` no `sw.js`. `python scripts/test_dados.py` falha se divergirem. Ao publicar uma nova versão, atualize os dois juntos. O service worker usa `network-first` para a navegação e `cache-first` para fontes/ícones; o tema é escuro fixo (`color-scheme: dark`) e as fontes Plus Jakarta Sans/JetBrains Mono são auto-hospedadas em `assets/fonts/` (licenças OFL).