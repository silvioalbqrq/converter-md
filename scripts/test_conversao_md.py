# -*- coding: utf-8 -*-
"""Testa md_convert.py: Markdown -> PDF/DOCX/PPTX/XLSX/XLS/CSV/JSON/XML/HTML/TXT.

Uso: pip install python-docx python-pptx openpyxl reportlab xlwt
     python scripts/test_conversao_md.py
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from docx import Document  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from pptx import Presentation  # noqa: E402

from md_convert import FORMATS_MD, convert_md  # noqa: E402

AMOSTRA = """# Relatório Trimestral

Receita **total** com *detalhe* e `codigo` e [link](https://example.com).

## Receita por Região

| Região | Receita |
|---|---|
| Sudeste | R$ 120.000 |
| Sul | R$ 85.000 |

- Meta atingida
- Crescimento de 12%

1. Primeiro passo
2. Segundo passo

```python
print("olá")
```
"""

falhas = []


def checar(cond, msg):
    print(f"  {'ok  ' if cond else 'FALHA' } {msg}")
    if not cond:
        falhas.append(msg)


def ler_docx(dados):
    doc = Document(io.BytesIO(dados))
    textos = [p.text for p in doc.paragraphs]
    celulas = [[c.text for c in l.cells] for t in doc.tables for l in t.rows]
    return textos, celulas


def main() -> int:
    checar(list(FORMATS_MD) == ["pdf", "docx", "pptx", "xlsx", "xls", "csv", "json", "xml", "html", "txt"],
           "10 formatos de saida na ordem esperada")
    saidas = {fmt: convert_md(AMOSTRA, fmt) for fmt in FORMATS_MD}
    for fmt, dados in saidas.items():
        checar(bool(dados), f"{fmt}: gera bytes ({len(dados)} bytes)")

    txt = saidas["txt"].decode("utf-8")
    checar("Relatório Trimestral" in txt and "**" not in txt, "txt: texto puro, sem sintaxe md")
    checar("Sudeste | R$ 120.000" in txt and "- Meta atingida" in txt and "1. Primeiro passo" in txt,
           "txt: tabela e listas preservadas")

    html = saidas["html"].decode("utf-8")
    checar("<h1>Relatório Trimestral</h1>" in html and "<strong>total</strong>" in html
           and "<table>" in html and 'href="https://example.com"' in html
           and "print(&quot;olá&quot;)" in html, "html: titulos, negrito, tabela, link e codigo escapados")

    linhas = list(csv.reader(io.StringIO(saidas["csv"].decode("utf-8-sig")), delimiter=";"))
    checar(linhas[0] == ["Região", "Receita"] and linhas[1] == ["Sudeste", "R$ 120.000"],
           "csv: cabecalho e primeira linha da tabela (delimitador ;)")

    dados_json = json.loads(saidas["json"])
    checar(dados_json["titulos"][0] == {"nivel": 1, "texto": "Relatório Trimestral"}
           and dados_json["tabelas"][0]["linhas"][1] == ["Sul", "R$ 85.000"]
           and dados_json["blocos_codigo"][0]["linguagem"] == "python",
           "json: estrutura titulo/tabela/codigo")

    raiz = ET.fromstring(saidas["xml"])
    celula = raiz.find("./tabela/linha/celula")
    checar(raiz.tag == "markdown" and celula is not None and celula.text == "Sudeste",
           "xml: <markdown><tabela><linha><celula>")

    textos, celulas = ler_docx(saidas["docx"])
    checar(any("Relatório Trimestral" in t for t in textos) and celulas[0] == ["Região", "Receita"]
           and celulas[1] == ["Sudeste", "R$ 120.000"], "docx: titulo e tabela relidos")

    prs = Presentation(io.BytesIO(saidas["pptx"]))
    titulos = [s.shapes.title.text for s in prs.slides if s.shapes.title]
    checar("Relatório Trimestral" in titulos and "Receita por Região" in titulos,
           f"pptx: um slide por titulo H1/H2 ({titulos})")

    wb = load_workbook(io.BytesIO(saidas["xlsx"]))
    ws = wb["Tabela 1"]
    checar((ws["A1"].value, ws["B1"].value, ws["A2"].value) == ("Região", "Receita", "Sudeste"),
           "xlsx: aba 'Tabela 1' com cabecalho")

    checar(saidas["xls"][:4] == b"\xd0\xcf\x11\xe0", "xls: cabeca OLE do formato legado")
    checar(saidas["pdf"][:4] == b"%PDF", "pdf: cabecalho %PDF")

    # Sem tabela: CSV/planilha viram uma coluna so; JSON segue estruturado.
    simples = "# Titulo\n\nUma frase.\n"
    linhas = list(csv.reader(io.StringIO(convert_md(simples, "csv").decode("utf-8-sig")), delimiter=";"))
    checar(linhas == [["Titulo"], ["Uma frase."]], "csv sem tabela: uma coluna por bloco")

    try:
        convert_md(AMOSTRA, "epub")
        checar(False, "formato invalido levanta ValueError")
    except ValueError:
        checar(True, "formato invalido levanta ValueError")

    if falhas:
        print(f"\n{len(falhas)} falha(s).")
        return 1
    print("\nTudo certo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
