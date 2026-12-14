import streamlit as st
import tempfile
import os
import io
import zipfile
import hashlib

try:
    from markitdown import MarkItDown
    MARKITDOWN_DISPONIVEL = True
    MARKITDOWN_ERRO = ""
except ImportError as e:
    MARKITDOWN_DISPONIVEL = False
    MARKITDOWN_ERRO = str(e)

from md_convert import FORMATS_MD, convert_md

# 1. Configuração da página e tema
st.set_page_config(
    page_title="Conversor ⇄ Markdown — MarkItDown Web",
    page_icon="📝",
    layout="centered",
    initial_sidebar_state="expanded"
)

MAX_MB_POR_ARQUIVO = 50
MAX_BYTES = MAX_MB_POR_ARQUIVO * 1024 * 1024
MAX_ARQUIVOS = 20  # teto por envio: a VM gratuita e uma so para todos os visitantes
MAX_HISTORICO = 20  # teto de itens guardados na sessao (memoria)

# 2. CSS Customizado para Dark Mode Profissional
st.markdown("""
    <style>
    /* Fundo da Aplicação */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Fontes e Títulos */
    h1, h2, h3, h4, label {
        color: #f0f6fc !important;
        font-weight: 700 !important;
    }

    /* Texto base: garante contraste #c9d1d9 sobre #0d1117 */
    .stApp p, .stApp li, .stApp span, .stApp div,
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li,
    div[data-testid="stMarkdownContainer"] span {
        color: #c9d1d9;
    }
    div[data-testid="stMarkdownContainer"] strong {
        color: #f0f6fc !important;
    }
    a, div[data-testid="stMarkdownContainer"] a {
        color: #58a6ff !important;
    }

    /* Sidebar: texto apagado ficava ilegível */
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] li,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p {
        color: #c9d1d9 !important;
    }
    section[data-testid="stSidebar"] strong {
        color: #f0f6fc !important;
    }

    /* Alertas: o fundo CLARO padrao do Streamlit apagava o texto claro (caixa vazia).
       Forca fundo escuro no container E nos tipos (os testids variam por versao). */
    div[data-testid="stAlert"], div[data-testid*="Alert"],
    div[data-testid="stInfo"], div[data-testid="stSuccess"],
    div[data-testid="stWarning"], div[data-testid="stError"] {
        background-color: #161b22 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
        color: #c9d1d9 !important;
    }
    div[data-testid="stAlert"] p, div[data-testid="stAlert"] span, div[data-testid="stAlert"] div,
    div[data-testid="stInfo"] p, div[data-testid="stInfo"] span, div[data-testid="stInfo"] div,
    div[data-testid="stSuccess"] p, div[data-testid="stSuccess"] span, div[data-testid="stSuccess"] div,
    div[data-testid="stWarning"] p, div[data-testid="stWarning"] span, div[data-testid="stWarning"] div,
    div[data-testid="stError"] p, div[data-testid="stError"] span, div[data-testid="stError"] div {
        color: #c9d1d9 !important;
    }
    /* Mantém a faixinha lateral colorida de cada tipo via borda esquerda */
    div[data-testid="stInfo"] { border-left: 4px solid #1f6beb !important; }
    div[data-testid="stSuccess"] { border-left: 4px solid #238636 !important; }
    div[data-testid="stWarning"] { border-left: 4px solid #d29922 !important; }
    div[data-testid="stError"] { border-left: 4px solid #f85149 !important; }

    /* Expander: header branco com texto claro = ilegível */
    details[data-testid="stExpander"],
    div[data-testid="stExpander"] {
        background-color: #161b22 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
    }
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] summary p,
    div[data-testid="stExpander"] summary span {
        color: #f0f6fc !important;
    }
    div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        background-color: #0d1117 !important;
    }

    /* Caption "Powered by...": cinza legível, não apagado */
    div[data-testid="stCaptionContainer"],
    div[data-testid="stCaptionContainer"] p,
    div[data-testid="stCaptionContainer"] span {
        color: #8b949e !important;
    }

    /* Uploader: texto auxiliar cinza-claro sobre fundo escuro */
    div[data-testid="stFileUploader"] small,
    div[data-testid="stFileUploader"] span,
    div[data-testid="stFileUploaderDropzone"] small,
    div[data-testid="stFileUploaderDropzone"] span,
    div[data-testid="stFileUploaderDropzoneInstructions"] {
        color: #8b949e !important;
    }
    div[data-testid="stFileUploaderDropzone"] button {
        color: #f0f6fc !important;
        border-color: #30363d !important;
    }

    /* Code inline (.md etc): fundo preto, texto claro */
    code {
        background-color: #010409 !important;
        color: #f0f6fc !important;
        border: 1px solid #30363d !important;
        border-radius: 4px !important;
        padding: 1px 5px !important;
    }

    /* Container de Categorias e Cards */
    .cat-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 20px;
    }

    /* Badges de extensões */
    .badge-doc { background-color: #1f6beb22; border: 1px solid #1f6beb; color: #58a6ff; font-size: 0.8rem; padding: 2px 8px; border-radius: 6px; font-family: monospace; }
    .badge-data { background-color: #23863622; border: 1px solid #238636; color: #3fb950; font-size: 0.8rem; padding: 2px 8px; border-radius: 6px; font-family: monospace; }
    .badge-web { background-color: #8957e522; border: 1px solid #8957e5; color: #bc8cff; font-size: 0.8rem; padding: 2px 8px; border-radius: 6px; font-family: monospace; }
    .badge-zip { background-color: #d2992222; border: 1px solid #d29922; color: #e3b341; font-size: 0.8rem; padding: 2px 8px; border-radius: 6px; font-family: monospace; }

    /* Área de Upload */
    div[data-testid="stFileUploader"] {
        background-color: #161b22;
        border: 1px dashed #30363d;
        border-radius: 10px;
        padding: 10px;
    }

    /* Botão Principal */
    .stButton>button, .stDownloadButton>button {
        background-color: #238636 !important;
        color: #ffffff !important;
        border: 1px solid rgba(240,246,252,0.1) !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        width: 100%;
        transition: all 0.2s ease;
    }
    .stButton>button:hover, .stDownloadButton>button:hover {
        background-color: #2ea043 !important;
        transform: translateY(-1px);
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #30363d;
    }
    </style>
""", unsafe_allow_html=True)

# 3. Cabeçalho e contexto
st.title("📝 Conversor ⇄ Markdown (.md)")
st.caption("⚡ Powered by **Microsoft MarkItDown Engine** · e conversor reverso `.md → arquivo`")

st.info(
    "Duas direções: **arquivo → Markdown** (PDF, Word, Excel, HTML… viram `.md` limpo) e "
    "**Markdown → arquivo** (`.md` vira PDF, DOCX, PPTX, XLSX, XLS, CSV, JSON, XML, HTML ou TXT). "
    f"Limite de **{MAX_MB_POR_ARQUIVO} MB por arquivo**. Na primeira abertura o Streamlit Cloud gratuito pode levar ~1 min (cold start)."
)

# 4. Formatos suportados (sincronizado com o uploader + landing page)
with st.expander("📂 Categorias e Formatos Aceitos", expanded=True):
    st.markdown("""
    * 📄 **Documentos:** <span class="badge-doc">.pdf</span> <span class="badge-doc">.docx</span> <span class="badge-doc">.pptx</span>
    * 📊 **Planilhas & Dados:** <span class="badge-data">.xlsx</span> <span class="badge-data">.xls</span> <span class="badge-data">.csv</span> <span class="badge-data">.json</span> <span class="badge-data">.xml</span>
    * 🌐 **Web & Texto:** <span class="badge-web">.html</span> <span class="badge-web">.htm</span> <span class="badge-web">.txt</span>
    * 📦 **Compactados:** <span class="badge-zip">.zip</span>
    * ↩️ **Saída a partir de .md** (modo "Markdown → Arquivo"): <span class="badge-doc">.pdf</span> <span class="badge-doc">.docx</span> <span class="badge-doc">.pptx</span> <span class="badge-data">.xlsx</span> <span class="badge-data">.xls</span> <span class="badge-data">.csv</span> <span class="badge-data">.json</span> <span class="badge-data">.xml</span> <span class="badge-web">.html</span> <span class="badge-web">.txt</span>
    """, unsafe_allow_html=True)

# 5. Sidebar com "Como Funciona" e Histórico
with st.sidebar:
    st.header("⚙️ Como Funciona")
    st.markdown("""
    1. **Direção:** Escolha no topo: arquivo → Markdown ou Markdown → arquivo.
    2. **Upload:** Envie um ou mais arquivos (até 50 MB cada).
    3. **Conversão:** A engine preserva texto, tabelas e listas.
    4. **Download:** Baixe o arquivo convertido (`.md`, PDF, DOCX, planilha…) direto.
    """)
    st.divider()
    st.markdown("🔗 **Links Úteis**")
    st.markdown("[Repositório no GitHub](https://github.com/silvioalbqrq/converter-md)")
    st.markdown("[Landing Page](https://silvioalbqrq.github.io/converter-md/)")

# 6. Inicialização do Histórico de Conversões na Sessão
if "historico" not in st.session_state:
    st.session_state.historico = []

# Direção da conversão (o sentido reverso não depende da engine MarkItDown)
MODO_PARA_MD = "Arquivo → Markdown (.md)"
modo = st.radio(
    "Direção da conversão:",
    [MODO_PARA_MD, "Markdown (.md) → Arquivo"],
    horizontal=True,
)

# Aviso crítico se a engine não instalou (antes falhava em silêncio)
if modo == MODO_PARA_MD and not MARKITDOWN_DISPONIVEL:
    st.error(
        "❌ Engine `markitdown` não instalada no servidor. "
        "Verifique o `requirements.txt` e faça redeploy no Streamlit Cloud."
    )
    if MARKITDOWN_ERRO:
        st.code(MARKITDOWN_ERRO)
    st.stop()


def _file_uid(file) -> str:
    """Gera chave única estável por upload (evita colisão de arquivos com mesmo nome)."""
    fid = getattr(file, "file_id", None) or getattr(file, "id", None)
    base = f"{getattr(file, 'name', 'file')}-{getattr(file, 'size', 0)}-{fid or id(file)}"
    return hashlib.md5(base.encode("utf-8")).hexdigest()[:10]


@st.cache_data(show_spinner=False, max_entries=16)
def _converter_bytes(dados: bytes, extensao: str) -> str:
    """MarkItDown cacheado por conteudo: rerun do Streamlit nao reconverte o mesmo arquivo."""
    md = MarkItDown()
    with tempfile.NamedTemporaryFile(delete=False, suffix=extensao) as tmp:
        tmp.write(dados)
        tmp_path = tmp.name
    try:
        return md.convert(tmp_path).text_content or ""
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@st.cache_data(show_spinner=False, max_entries=32)
def _converter_md_cache(texto: str, formato: str) -> bytes:
    return convert_md(texto, formato)


def _build_zip(historico: list) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        usados = set()
        for item in historico:
            # Sentido reverso guarda bytes + extensão; o clássico guarda o texto .md
            if "dados" in item:
                nome_base = os.path.splitext(item.get("saida", item["nome"]))[0] or "arquivo"
                nome_saida = f"{nome_base}{item.get('ext', '.md')}"
                dados = item["dados"]
            else:
                nome_base = os.path.splitext(item["nome"])[0] or "arquivo"
                nome_saida = f"{nome_base}.md"
                dados = item.get("conteudo", "")
            # Evita sobrescrever dentro do zip se houver nomes repetidos
            nome_unico, i = nome_saida, 1
            while nome_unico in usados:
                i += 1
                nome_unico = f"{nome_base}-{i}{os.path.splitext(nome_saida)[1]}"
            usados.add(nome_unico)
            zf.writestr(nome_unico, dados)
    buf.seek(0)
    return buf.getvalue()


# 7. Componente de Upload com suporte a MÚLTIPLOS arquivos
extensoes_permitidas = [
    "pdf", "docx", "pptx", "xlsx", "xls", "csv",
    "json", "xml", "html", "htm", "txt", "zip"
]

uploaded_files = []
if modo == MODO_PARA_MD:
    uploaded_files = st.file_uploader(
        f"Arraste e solte seus arquivos aqui (múltiplos, até {MAX_MB_POR_ARQUIVO} MB cada)",
        type=extensoes_permitidas,
        accept_multiple_files=True,
        key="uploader_para_md",
    ) or []

if len(uploaded_files) > MAX_ARQUIVOS:
    st.warning(f"⚠️ Só os primeiros {MAX_ARQUIVOS} arquivos serão convertidos (vieram {len(uploaded_files)}).")
    uploaded_files = uploaded_files[:MAX_ARQUIVOS]

if uploaded_files:

    for file in uploaded_files:
        uid = _file_uid(file)
        tamanho = getattr(file, "size", 0) or len(file.getvalue())

        st.divider()
        st.subheader(f"📄 Arquivo: {file.name}")

        # Validação de tamanho (evita estouro de RAM no Cloud gratuito)
        if tamanho > MAX_BYTES:
            st.warning(
                f"⚠️ `{file.name}` tem {tamanho / 1024 / 1024:.1f} MB e excede o limite de "
                f"{MAX_MB_POR_ARQUIVO} MB. Divida o arquivo ou comprima antes de enviar."
            )
            continue

        extensao = os.path.splitext(file.name)[1].lower()

        # Feedback visual com progresso/spinner (conversao cacheada por conteudo)
        with st.spinner(f"Convertendo {file.name}..."):
            try:
                conteudo_md = _converter_bytes(file.getvalue(), extensao)

                if not conteudo_md.strip():
                    st.warning(
                        f"Nenhum texto extraído de `{file.name}`. "
                        "PDFs escaneados (só imagem, sem OCR) retornam vazio."
                    )
                    continue

                st.success("Conversão concluída com sucesso!")
                st.caption(f"{len(conteudo_md):,} caracteres · {len(conteudo_md.encode('utf-8')) / 1024:.1f} KB em Markdown")

                # Preview do resultado (key única por upload)
                st.text_area(
                    "Preview do Markdown gerado (selecione e Ctrl+C para copiar):",
                    value=conteudo_md,
                    height=250,
                    key=f"preview_{uid}",
                )

                col1, col2 = st.columns(2)

                # Botão de Download individual
                nome_base = os.path.splitext(file.name)[0]
                with col1:
                    st.download_button(
                        label="📥 Baixar .md",
                        data=conteudo_md,
                        file_name=f"{nome_base}.md",
                        mime="text/markdown",
                        key=f"dl_{uid}",
                    )
                with col2:
                    st.download_button(
                        label="📋 Baixar .txt",
                        data=convert_md(conteudo_md, "txt"),
                        file_name=f"{nome_base}.txt",
                        mime="text/plain",
                        key=f"txt_{uid}",
                    )

                # Armazena no Histórico da Sessão (deduplica por uid, não só por nome)
                if uid not in [h.get("uid") for h in st.session_state.historico]:
                    st.session_state.historico.append(
                        {"uid": uid, "nome": file.name, "conteudo": conteudo_md}
                    )
                    st.session_state.historico = st.session_state.historico[-MAX_HISTORICO:]

            except Exception as e:
                st.error(f"Erro ao converter {file.name}: {str(e)}")

# 8. Sentido reverso: .md → PDF/DOCX/PPTX/XLSX/XLS/CSV/JSON/XML/HTML/TXT
if modo != MODO_PARA_MD:
    st.caption(
        "Envie arquivos `.md`: para cada um, escolha o formato de saída e baixe. "
        "CSV usa a primeira tabela, XLSX/XLS uma aba por tabela (sem tabela, uma coluna por bloco de texto); "
        "JSON/XML são a estrutura (títulos, parágrafos, listas, tabelas, código); "
        "no PPTX, títulos `#`/`##` viram slides."
    )
    arquivos_md = st.file_uploader(
        f"Arraste seus arquivos .md aqui (múltiplos, até {MAX_MB_POR_ARQUIVO} MB cada)",
        type=["md", "markdown"],
        accept_multiple_files=True,
        key="uploader_de_md",
    ) or []

    if len(arquivos_md) > MAX_ARQUIVOS:
        st.warning(f"⚠️ Só os primeiros {MAX_ARQUIVOS} arquivos serão convertidos (vieram {len(arquivos_md)}).")
        arquivos_md = arquivos_md[:MAX_ARQUIVOS]

    for file in arquivos_md:
        uid = _file_uid(file)
        tamanho = getattr(file, "size", 0) or len(file.getvalue())

        st.divider()
        st.subheader(f"📝 Arquivo: {file.name}")

        if tamanho > MAX_BYTES:
            st.warning(
                f"⚠️ `{file.name}` tem {tamanho / 1024 / 1024:.1f} MB e excede o limite de "
                f"{MAX_MB_POR_ARQUIVO} MB. Divida o arquivo antes de enviar."
            )
            continue

        try:
            texto_md = file.getvalue().decode("utf-8-sig")
        except UnicodeDecodeError:
            st.error(f"❌ `{file.name}` não é texto UTF-8 válido (abrir como .md num editor de texto resolve).")
            continue

        if not texto_md.strip():
            st.warning(f"Nenhum conteúdo em `{file.name}`.")
            continue

        formato = st.selectbox(
            "Converter para:",
            options=list(FORMATS_MD),
            format_func=lambda f: FORMATS_MD[f][0],
            key=f"mdformato_{uid}",
        )
        nome_base = os.path.splitext(file.name)[0] or "arquivo"
        _, ext_saida, mime_saida = FORMATS_MD[formato]

        with st.spinner(f"Convertendo {file.name} para {ext_saida}..."):
            try:
                dados_saida = _converter_md_cache(texto_md, formato)
            except Exception as e:
                st.error(f"Erro ao converter {file.name}: {str(e)}")
                continue

        st.success("Conversão concluída com sucesso!")
        st.caption(f"{len(texto_md):,} caracteres · {len(dados_saida) / 1024:.1f} KB em {ext_saida}")
        st.download_button(
            label=f"📥 Baixar {nome_base}{ext_saida}",
            data=dados_saida,
            file_name=f"{nome_base}{ext_saida}",
            mime=mime_saida,
            key=f"dlmd_{uid}_{formato}",
        )

        uid_saida = f"{uid}-{formato}"
        if uid_saida not in [h.get("uid") for h in st.session_state.historico]:
            st.session_state.historico.append(
                {"uid": uid_saida, "nome": file.name, "saida": f"{nome_base}{ext_saida}",
                 "dados": dados_saida, "ext": ext_saida}
            )
            st.session_state.historico = st.session_state.historico[-MAX_HISTORICO:]

# Display do Histórico na Sidebar + ações globais
if st.session_state.historico:
    st.sidebar.divider()
    st.sidebar.subheader("📜 Histórico da Sessão")
    for item in st.session_state.historico:
        if "dados" in item:
            kb = len(item["dados"]) / 1024
            rotulo = f"{item['nome']} → {item.get('saida', '')}"
        else:
            kb = len(item.get("conteudo", "").encode("utf-8")) / 1024
            rotulo = item["nome"]
        st.sidebar.text(f"• {rotulo} ({kb:.0f} KB)")

    col_h1, col_h2 = st.sidebar.columns(2)
    with col_h1:
        if st.sidebar.button("🗑️ Limpar", key="btn_limpar_hist"):
            st.session_state.historico = []
            st.rerun()
    with col_h2:
        # ZIP so recompila quando o historico muda (nao a cada rerun)
        chave_zip = tuple(h.get("uid") for h in st.session_state.historico)
        if st.session_state.get("_zip_chave") != chave_zip:
            st.session_state["_zip_bytes"] = _build_zip(st.session_state.historico)
            st.session_state["_zip_chave"] = chave_zip
        zip_bytes = st.session_state["_zip_bytes"]
        st.sidebar.download_button(
            label="📦 Tudo .zip",
            data=zip_bytes,
            file_name="conversoes_markdown.zip",
            mime="application/zip",
            key="btn_baixar_tudo",
        )
