# -*- coding: utf-8 -*-
"""Conversao reversa: Markdown (.md) -> PDF, DOCX, PPTX, XLSX, XLS, CSV, JSON, XML, HTML, TXT.

Unico parser simples (titulos, paragrafos, listas, tabelas GFM, blocos de codigo,
negrito/italico/codigo/link inline) + um renderizador por formato.
Libs pesadas (docx/pptx/openpyxl/reportlab/xlwt) sao importadas dentro de cada
funcao: importar este modulo nao exige nenhuma delas.

Limitacoes conhecidas (Markdown basico): sem Setext, sem imagens (vira o texto
alternativo), sem HTML embutido, sem listas aninhadas; italico dentro de negrito
achata para negrito. No PDF, caracteres fora do Latin-1 (emoji etc.) viram "?".
"""
from __future__ import annotations

import csv
import html as _html
import io
import json
import re
import xml.etree.ElementTree as ET

# chave -> (rotulo, extensao, mime)
FORMATS_MD = {
    "pdf": ("📕 PDF", ".pdf", "application/pdf"),
    "docx": ("📘 Word (.docx)", ".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "pptx": ("📙 PowerPoint (.pptx)", ".pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    "xlsx": ("📊 Excel (.xlsx)", ".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "xls": ("📊 Excel antigo (.xls)", ".xls", "application/vnd.ms-excel"),
    "csv": ("📑 CSV (; p/ Excel pt-BR)", ".csv", "text/csv"),
    "json": ("🔎 JSON estruturado", ".json", "application/json"),
    "xml": ("🔎 XML estruturado", ".xml", "application/xml"),
    "html": ("🌐 HTML", ".html", "text/html"),
    "txt": ("📄 Texto puro (.txt)", ".txt", "text/plain"),
}

_INLINE_RE = re.compile(
    r"(?P<img>!\[(?P<img_alt>[^\]]*)\]\([^)]*\))"
    r"|(?P<link>\[(?P<link_text>[^\]]+)\]\((?P<link_url>[^)]+)\))"
    r"|(?P<code>`[^`]+`)"
    r"|(?P<bold>\*\*(?:[^*]|\*(?!\*))+\*\*|__[^_]+__)"
    r"|(?P<italic>\*[^*]+\*|_[^_]+_)"
)


def _tokens(raw: str):
    """Tokens inline: (tipo, texto, url) com tipo em texto/negrito/italico/codigo/link."""
    out, pos = [], 0
    for m in _INLINE_RE.finditer(raw):
        if m.start() > pos:
            out.append(("texto", raw[pos:m.start()], ""))
        if m.group("img") is not None:
            out.append(("texto", m.group("img_alt"), ""))
        elif m.group("link") is not None:
            url = m.group("link_url").split()[0]
            esquema = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", url)
            if esquema and esquema.group(1).lower() not in ("http", "https", "mailto"):
                out.append(("texto", m.group("link_text"), ""))  # esquema nao permitido: so o texto
            else:
                out.append(("link", m.group("link_text"), url))
        elif m.group("code") is not None:
            out.append(("codigo", m.group("code")[1:-1], ""))
        elif m.group("bold") is not None:
            # Negrito pode conter italico/codigo/link: achata mantendo codigo/link, resto vira negrito
            for tipo, texto, url in _tokens(m.group("bold")[2:-2]):
                out.append((tipo if tipo in ("codigo", "link") else "negrito", texto, url))
        else:
            for tipo, texto, url in _tokens(m.group("italic")[1:-1]):
                out.append((tipo if tipo in ("codigo", "link") else "italico", texto, url))
        pos = m.end()
    if pos < len(raw):
        out.append(("texto", raw[pos:], ""))
    return out


def inline_plain(raw: str) -> str:
    return "".join(t[1] for t in _tokens(raw))


def inline_html(raw: str) -> str:
    parts = []
    for tipo, texto, url in _tokens(raw):
        e = _html.escape(texto)
        if tipo == "negrito":
            parts.append(f"<strong>{e}</strong>")
        elif tipo == "italico":
            parts.append(f"<em>{e}</em>")
        elif tipo == "codigo":
            parts.append(f"<code>{e}</code>")
        elif tipo == "link":
            parts.append(f'<a href="{_html.escape(url, quote=True)}">{e}</a>')
        else:
            parts.append(e)
    return "".join(parts)


def inline_reportlab(raw: str) -> str:
    parts = []
    for tipo, texto, url in _tokens(raw):
        e = _html.escape(texto)
        if tipo == "negrito":
            parts.append(f"<b>{e}</b>")
        elif tipo == "italico":
            parts.append(f"<i>{e}</i>")
        elif tipo == "codigo":
            parts.append(f'<font face="Courier">{e}</font>')
        elif tipo == "link":
            parts.append(f'<link href="{_html.escape(url, quote=True)}">{e}</link>')
        else:
            parts.append(e)
    return "".join(parts)


def _celulas(linha: str):
    partes = [c.strip() for c in linha.strip().strip("|").split("|")]
    return partes


def parse_markdown(texto: str) -> list:
    """Markdown -> lista de blocos (titulo/paragrafo/lista/tabela/codigo)."""
    linhas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocos, paragrafo = [], []

    def flush_para():
        if paragrafo:
            blocos.append({"tipo": "paragrafo", "texto": " ".join(paragrafo)})
            paragrafo.clear()

    i = 0
    while i < len(linhas):
        linha = linhas[i]
        stripped = linha.strip()

        cerca = re.match(r"^(`{3,})([^`]*)$", stripped)
        if cerca:  # bloco de codigo cercado (fecha so com cerca do mesmo tamanho ou maior)
            flush_para()
            tam = len(cerca.group(1))
            codigo, i = [], i + 1
            while i < len(linhas) and not re.match(rf"^`{{{tam},}}\s*$", linhas[i].strip()):
                codigo.append(linhas[i])
                i += 1
            i += 1  # pula o fechamento (ou EOF)
            blocos.append({"tipo": "codigo", "texto": "\n".join(codigo),
                           "linguagem": cerca.group(2).strip().split()[0] if cerca.group(2).strip() else ""})
            continue

        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", stripped)
        if m:
            flush_para()
            blocos.append({"tipo": "titulo", "nivel": len(m.group(1)), "texto": m.group(2)})
            i += 1
            continue

        # Tabela GFM: separador com o mesmo numero de celulas do cabecalho, so tracejado
        cabecalho = _celulas(linha) if "|" in linha else []
        separador = _celulas(linhas[i + 1]) if i + 1 < len(linhas) else []
        if cabecalho and len(separador) == len(cabecalho) and all(re.fullmatch(r":?-+:?", c) for c in separador):
            flush_para()
            corpo, i = [], i + 2
            while i < len(linhas) and linhas[i].strip() and "|" in linhas[i]:
                cel = _celulas(linhas[i])
                corpo.append((cel + [""] * len(cabecalho))[:len(cabecalho)])
                i += 1
            blocos.append({"tipo": "tabela", "cabecalho": cabecalho, "linhas": corpo})
            continue

        m = re.match(r"^\s*[-*+]\s+(.*)$", linha)
        ordenada = False
        if not m:
            m = re.match(r"^\s*\d+[.)]\s+(.*)$", linha)
            ordenada = bool(m)
        if m:
            flush_para()
            itens = [m.group(1).strip()]
            i += 1
            padrao = r"^\s*\d+[.)]\s+" if ordenada else r"^\s*[-*+]\s+"
            while i < len(linhas):
                mm = re.match(padrao + r"(.*)$", linhas[i])
                if not mm:
                    break
                itens.append(mm.group(1).strip())
                i += 1
            blocos.append({"tipo": "lista", "ordenada": ordenada, "itens": itens})
            continue

        if not stripped:
            flush_para()
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):  # linha horizontal
            flush_para()
            i += 1
            continue

        paragrafo.append(re.sub(r"^\s*>\s?", "", linha).strip())  # blockquote -> paragrafo
        i += 1

    flush_para()
    return blocos


# ---------------------------------------------------------------- renderizadores

def para_txt(blocos) -> bytes:
    saida = []
    for b in blocos:
        if b["tipo"] == "titulo":
            saida += [inline_plain(b["texto"]), ""]
        elif b["tipo"] == "paragrafo":
            saida += [inline_plain(b["texto"]), ""]
        elif b["tipo"] == "lista":
            for n, item in enumerate(b["itens"], 1):
                saida.append(f"{n}. {inline_plain(item)}" if b["ordenada"] else f"- {inline_plain(item)}")
            saida.append("")
        elif b["tipo"] == "tabela":
            saida.append(" | ".join(inline_plain(c) for c in b["cabecalho"]))
            for linha in b["linhas"]:
                saida.append(" | ".join(inline_plain(c) for c in linha))
            saida.append("")
        elif b["tipo"] == "codigo":
            saida += [b["texto"], ""]
    return ("\n".join(saida).rstrip() + "\n").encode("utf-8")


def para_html(blocos) -> bytes:
    titulo = next((inline_plain(b["texto"]) for b in blocos if b["tipo"] == "titulo" and b["nivel"] == 1), "Documento")
    partes = []
    for b in blocos:
        if b["tipo"] == "titulo":
            partes.append(f"<h{b['nivel']}>{inline_html(b['texto'])}</h{b['nivel']}>")
        elif b["tipo"] == "paragrafo":
            partes.append(f"<p>{inline_html(b['texto'])}</p>")
        elif b["tipo"] == "lista":
            tag = "ol" if b["ordenada"] else "ul"
            itens = "".join(f"<li>{inline_html(i)}</li>" for i in b["itens"])
            partes.append(f"<{tag}>{itens}</{tag}>")
        elif b["tipo"] == "tabela":
            cab = "".join(f"<th>{inline_html(c)}</th>" for c in b["cabecalho"])
            corpo = "".join("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in l) + "</tr>" for l in b["linhas"])
            partes.append(f"<table><thead><tr>{cab}</tr></thead><tbody>{corpo}</tbody></table>")
        elif b["tipo"] == "codigo":
            partes.append(f"<pre><code>{_html.escape(b['texto'])}</code></pre>")
    documento = (
        "<!DOCTYPE html>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{_html.escape(titulo)}</title>\n"
        "<style>body{font-family:system-ui,sans-serif;max-width:800px;margin:2rem auto;padding:0 1rem;line-height:1.6}"
        "table{border-collapse:collapse}th,td{border:1px solid #999;padding:4px 10px}"
        "code{background:#eee;padding:1px 5px}pre{background:#eee;padding:12px;overflow-x:auto}</style>\n"
        f"</head>\n<body>\n{chr(10).join(partes)}\n</body>\n</html>\n"
    )
    return documento.encode("utf-8")


def _segura_celula(valor: str) -> str:
    """Celula iniciada por =/+/-/@ vira formula no Excel: prefixa ' p/ ficar texto."""
    return "'" + valor if valor.lstrip(" \t")[:1] in ("=", "+", "-", "@") else valor


def _linhas_dados(blocos):
    """Linhas p/ CSV: so a primeira tabela; sem tabela, uma linha por bloco de texto."""
    tabelas = [b for b in blocos if b["tipo"] == "tabela"]
    if tabelas:
        t = tabelas[0]
        linhas = [[inline_plain(c) for c in t["cabecalho"]]]
        linhas += [[inline_plain(c) for c in l] for l in t["linhas"]]
        return [[_segura_celula(c) for c in l] for l in linhas]
    linhas = []
    for b in blocos:
        if b["tipo"] in ("titulo", "paragrafo"):
            linhas.append([inline_plain(b["texto"])])
        elif b["tipo"] == "lista":
            linhas += [[inline_plain(i)] for i in b["itens"]]
        elif b["tipo"] == "codigo":
            linhas += [[l] for l in b["texto"].split("\n") if l.strip()]
    return [[_segura_celula(c) for c in l] for l in linhas]


def para_csv(blocos) -> bytes:
    buf = io.StringIO(newline="")
    # ";" abre direto no Excel pt-BR (decimal virgula engole o CSV com virgula).
    csv.writer(buf, delimiter=";").writerows(_linhas_dados(blocos))
    return buf.getvalue().encode("utf-8-sig")  # BOM: Excel le UTF-8


def para_json(blocos) -> bytes:
    dados = {"titulos": [], "paragrafos": [], "listas": [], "tabelas": [], "blocos_codigo": []}
    for b in blocos:
        if b["tipo"] == "titulo":
            dados["titulos"].append({"nivel": b["nivel"], "texto": inline_plain(b["texto"])})
        elif b["tipo"] == "paragrafo":
            dados["paragrafos"].append(inline_plain(b["texto"]))
        elif b["tipo"] == "lista":
            dados["listas"].append({"ordenada": b["ordenada"], "itens": [inline_plain(i) for i in b["itens"]]})
        elif b["tipo"] == "tabela":
            dados["tabelas"].append({
                "cabecalho": [inline_plain(c) for c in b["cabecalho"]],
                "linhas": [[inline_plain(c) for c in l] for l in b["linhas"]],
            })
        elif b["tipo"] == "codigo":
            dados["blocos_codigo"].append({"linguagem": b["linguagem"], "codigo": b["texto"]})
    return (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def para_xml(blocos) -> bytes:
    raiz = ET.Element("markdown")
    for b in blocos:
        if b["tipo"] == "titulo":
            el = ET.SubElement(raiz, "titulo", nivel=str(b["nivel"]))
            el.text = inline_plain(b["texto"])
        elif b["tipo"] == "paragrafo":
            ET.SubElement(raiz, "paragrafo").text = inline_plain(b["texto"])
        elif b["tipo"] == "lista":
            el = ET.SubElement(raiz, "lista", ordenada="true" if b["ordenada"] else "false")
            for item in b["itens"]:
                ET.SubElement(el, "item").text = inline_plain(item)
        elif b["tipo"] == "tabela":
            el = ET.SubElement(raiz, "tabela")
            cab = ET.SubElement(el, "cabecalho")
            for c in b["cabecalho"]:
                ET.SubElement(cab, "celula").text = inline_plain(c)
            for linha in b["linhas"]:
                ln = ET.SubElement(el, "linha")
                for c in linha:
                    ET.SubElement(ln, "celula").text = inline_plain(c)
        elif b["tipo"] == "codigo":
            el = ET.SubElement(raiz, "codigo", linguagem=b["linguagem"])
            el.text = b["texto"]
    ET.indent(raiz)
    return ET.tostring(raiz, encoding="utf-8", xml_declaration=True)


def _folhas(blocos):
    """(nome, linhas) por planilha: uma aba por tabela; sem tabela, aba unica 'Texto'."""
    tabelas = [b for b in blocos if b["tipo"] == "tabela"]
    if tabelas:
        return [(f"Tabela {n}", [[_segura_celula(inline_plain(c)) for c in t["cabecalho"]]] +
                 [[_segura_celula(inline_plain(c)) for c in l] for l in t["linhas"]])
                for n, t in enumerate(tabelas, 1)]
    return [("Texto", _linhas_dados(blocos))]


def para_xlsx(blocos) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    wb.remove(wb.active)
    tem_tabela = any(b["tipo"] == "tabela" for b in blocos)
    for nome, linhas in _folhas(blocos):
        ws = wb.create_sheet(nome[:31])
        for r, linha in enumerate(linhas, 1):
            for c, valor in enumerate(linha, 1):
                cel = ws.cell(row=r, column=c, value=valor[:32767])
                if r == 1 and tem_tabela:
                    cel.font = Font(bold=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def para_xls(blocos) -> bytes:
    import xlwt  # formato legado .xls: limite de 65536 linhas por aba

    wb = xlwt.Workbook(encoding="utf-8")
    for nome, linhas in _folhas(blocos):
        ws = wb.add_sheet(nome[:31])
        for r, linha in enumerate(linhas[:65536]):
            for c, valor in enumerate(linha):
                ws.write(r, c, valor[:32767])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _runs_docx(paragrafo, raw: str):
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml.shared import qn
    from docx.oxml import OxmlElement

    for tipo, texto, url in _tokens(raw):
        if tipo == "link":
            hl = OxmlElement("w:hyperlink")
            hl.set(qn("r:id"), paragrafo.part.relate_to(url, RT.HYPERLINK, is_external=True))
            run = OxmlElement("w:r")
            rpr = OxmlElement("w:rPr")
            cor = OxmlElement("w:color"); cor.set(qn("w:val"), "0563C1"); rpr.append(cor)
            sub = OxmlElement("w:u"); sub.set(qn("w:val"), "single"); rpr.append(sub)
            run.append(rpr)
            t = OxmlElement("w:t"); t.text = texto; run.append(t)
            hl.append(run)
            paragrafo._p.append(hl)
            continue
        run = paragrafo.add_run(texto)
        run.bold = tipo == "negrito"
        run.italic = tipo == "italico"
        if tipo == "codigo":
            run.font.name = "Courier New"


def para_docx(blocos) -> bytes:
    from docx import Document

    doc = Document()
    for b in blocos:
        if b["tipo"] == "titulo":
            _runs_docx(doc.add_heading(level=min(b["nivel"], 6)), b["texto"])
        elif b["tipo"] == "paragrafo":
            _runs_docx(doc.add_paragraph(), b["texto"])
        elif b["tipo"] == "lista":
            estilo = "List Number" if b["ordenada"] else "List Bullet"
            for item in b["itens"]:
                _runs_docx(doc.add_paragraph(style=estilo), item)
        elif b["tipo"] == "tabela":
            tab = doc.add_table(rows=1, cols=len(b["cabecalho"]))
            tab.style = "Table Grid"
            for j, cab in enumerate(b["cabecalho"]):
                _runs_docx(tab.rows[0].cells[j].paragraphs[0], cab)
                for run in tab.rows[0].cells[j].paragraphs[0].runs:
                    run.bold = True
            for linha in b["linhas"]:
                celulas = tab.add_row().cells
                for j, valor in enumerate(linha):
                    _runs_docx(celulas[j].paragraphs[0], valor)
        elif b["tipo"] == "codigo":
            p = doc.add_paragraph()
            run = p.add_run(b["texto"])
            run.font.name = "Courier New"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def para_pptx(blocos) -> bytes:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()  # slide: titulo nivel 1/2 abre slide; resto vira topicos
    secoes, atual = [], {"titulo": "Documento", "itens": []}
    secoes.append(atual)
    for b in blocos:
        if b["tipo"] == "titulo" and b["nivel"] <= 2:
            atual = {"titulo": inline_plain(b["texto"]), "itens": []}
            secoes.append(atual)
        elif b["tipo"] == "titulo":
            atual["itens"].append(("topico", inline_plain(b["texto"])))
        elif b["tipo"] == "paragrafo":
            atual["itens"].append(("topico", inline_plain(b["texto"])))
        elif b["tipo"] == "lista":
            atual["itens"] += [("topico", inline_plain(i)) for i in b["itens"]]
        elif b["tipo"] == "codigo":
            atual["itens"].append(("topico", b["texto"].split("\n")[0][:80]))
        elif b["tipo"] == "tabela":
            atual["itens"].append(("tabela", b))
    # primeira secao sem titulo nem itens sai fora
    secoes = [s for s in secoes if s["titulo"] != "Documento" or s["itens"]] or secoes[:1]

    for secao in secoes:
        topicos = [v for k, v in secao["itens"] if k == "topico"]
        tabelas = [v for k, v in secao["itens"] if k == "tabela"]
        paginas = (len(topicos) + 7) // 8  # teto de itens/8, sem pagina vazia no fim
        titulos = [secao["titulo"]] + [f"{secao['titulo']} ({n})"
                                       for n in range(2, paginas + 1)] if topicos else [secao["titulo"]]
        for pagina, titulo_slide in enumerate(titulos):
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = titulo_slide
            tf = slide.placeholders[1].text_frame
            lote = topicos[pagina * 8:(pagina + 1) * 8]
            for i, texto in enumerate(lote):
                para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                para.text = texto
            if pagina == 0 and tabelas:
                t = tabelas[0]  # 1 tabela por slide (a primeira da secao)
                dados = [t["cabecalho"]] + t["linhas"]
                graf = slide.shapes.add_table(len(dados), len(t["cabecalho"]),
                                               Inches(0.5), Inches(1.6), Inches(9), Inches(4.5))
                for r, linha in enumerate(dados):
                    for c, valor in enumerate(linha):
                        graf.table.cell(r, c).text = inline_plain(valor)
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def para_pdf(blocos) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle

    estilos = {
        n: ParagraphStyle(f"h{n}", fontName="Helvetica-Bold", fontSize=22 - n * 3,
                         leading=27 - n * 3, spaceBefore=14, spaceAfter=6)
        for n in (1, 2, 3, 4, 5, 6)
    }
    normal = ParagraphStyle("normal", fontName="Helvetica", fontSize=11, leading=15, alignment=TA_LEFT)
    item = ParagraphStyle("item", parent=normal, leftIndent=18, bulletIndent=6, spaceAfter=3)
    codigo = ParagraphStyle("codigo", fontName="Courier", fontSize=9, leading=12,
                            backColor=colors.HexColor("#eeeeee"), borderPadding=6)

    def seguro(s: str) -> str:  # Helvetica do reportlab so cobre Latin-1
        return s.encode("latin-1", "replace").decode("latin-1")

    historia = []
    for b in blocos:
        if b["tipo"] == "titulo":
            historia.append(Paragraph(seguro(inline_reportlab(b["texto"])), estilos[min(b["nivel"], 6)]))
        elif b["tipo"] == "paragrafo":
            historia.append(Paragraph(seguro(inline_reportlab(b["texto"])), normal))
        elif b["tipo"] == "lista":
            for n, i in enumerate(b["itens"], 1):
                marcador = f"{n}." if b["ordenada"] else "•"
                historia.append(Paragraph(seguro(inline_reportlab(i)), item, bulletText=marcador))
        elif b["tipo"] == "tabela":
            dados = [[Paragraph(seguro(inline_reportlab(c)), normal) for c in b["cabecalho"]]]
            dados += [[Paragraph(seguro(inline_reportlab(c)), normal) for c in l] for l in b["linhas"]]
            tab = Table(dados, repeatRows=1)
            tab.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dddddd")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            historia.append(tab)
            historia.append(Spacer(1, 6))
        elif b["tipo"] == "codigo":
            historia.append(Preformatted(seguro(b["texto"]), codigo))
            historia.append(Spacer(1, 6))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=54, rightMargin=54,
                      topMargin=54, bottomMargin=54).build(historia)
    return buf.getvalue()


_RENDERIZADORES = {
    "pdf": para_pdf, "docx": para_docx, "pptx": para_pptx, "xlsx": para_xlsx,
    "xls": para_xls, "csv": para_csv, "json": para_json, "xml": para_xml,
    "html": para_html, "txt": para_txt,
}


def convert_md(texto: str, formato: str) -> bytes:
    if formato not in _RENDERIZADORES:
        raise ValueError(f"Formato de saida invalido: {formato!r}. Opcoes: {', '.join(FORMATS_MD)}")
    return _RENDERIZADORES[formato](parse_markdown(texto))
