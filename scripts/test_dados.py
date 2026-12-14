# -*- coding: utf-8 -*-
"""Regressao estrutural da landing converter-md (sem CDN bloqueante, landmark, PWA).

Uso: python scripts/test_dados.py
"""
from __future__ import annotations

import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def checar(cond, msg):
    if cond:
        print(f"  ok  {msg}")
    else:
        falhas.append(msg)
        print(f"  FALHA  {msg}")


def ler_rel(nome):
    with open(os.path.join(REPO, nome), encoding="utf-8") as fh:
        return fh.read()


def main() -> int:
    html = ler_rel("index.html")
    css_extraido = html  # CSS inline da landing
    sw = ler_rel("sw.js")

    print("Sem dependencias externas bloqueantes")
    checar("fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html, "sem Google Fonts")
    for rel in (
        os.path.join("assets", "fonts", "plus-jakarta-sans-latin.woff2"),
        os.path.join("assets", "fonts", "jetbrains-mono-latin.woff2"),
    ):
        checar(os.path.isfile(os.path.join(REPO, rel)) and os.path.getsize(os.path.join(REPO, rel)) > 1000,
               f"fonte local existe {rel}")

    print("Acessibilidade estrutural")
    checar("<main" in html and 'id="conteudo"' in html, "landmark <main> presente")
    checar('class="skip"' in html, "skip link presente")
    checar('aria-label="Abrir conversor no Streamlit em nova aba"' not in html, "CTA principal sem mismatch de nome")
    checar('aria-label="Ver código fonte no GitHub em nova aba"' not in html, "CTA GitHub sem mismatch de nome")
    checar("<header><span>relatorio" not in html, "panes do exemplo sem <header> aninhado (banner duplicado)")
    checar('name="color-scheme" content="dark"' in html, "color-scheme dark declarado")
    checar("prefers-reduced-motion" in css_extraido, "prefers-reduced-motion respeitado")
    checar("get this app back up" in html, "aviso de sleep/cold start visivel na landing")

    print("Versao dos assets")
    def grupo(padrao, texto):
        m = re.search(padrao, texto)
        return m.group(1) if m else None

    meta = grupo(r'<meta name="asset-v" content="([\w.-]+)"', html)
    swv = grupo(r'const VERSION = "([\w.-]+)"', sw)
    checar(bool(meta) and meta == swv, f"meta asset-v == SW VERSION ({meta} / {swv})")
    fav_v = grupo(r'favicon\.svg\?v=([\w.-]+)', html)
    checar(fav_v == meta, f"favicon ?v= acompanha asset-v ({fav_v})")

    print("Manifest")
    manifest = json.loads(ler_rel("site.webmanifest"))
    checar(manifest.get("start_url") == "./" and manifest.get("scope") == "./",
           "start_url/scope relativos ao subcaminho")

    print("App Streamlit")
    app = ler_rel("app.py")
    checar('div[data-testid="stInfo"]' in app and "#161b22" in app,
           "CSS de alertas forca fundo escuro tambem nos tipos stInfo/Success/Warning/Error")
    checar(os.path.isfile(os.path.join(REPO, ".streamlit", "config.toml")),
           ".streamlit/config.toml (maxUploadSize) presente")

    print("Sentido reverso (.md -> arquivo)")
    checar("Markdown (.md) → Arquivo" in app, "app expoe o modo Markdown -> Arquivo")
    checar("from md_convert import" in app and os.path.isfile(os.path.join(REPO, "md_convert.py")),
           "app importa md_convert.py presente no repo")
    checar("Markdown (.md) → Arquivo" in html, "landing anuncia a conversao reversa")
    sys.path.insert(0, REPO)
    from md_convert import FORMATS_MD  # noqa: E402  (stdlib-only na importacao)
    checar(list(FORMATS_MD) == ["pdf", "docx", "pptx", "xlsx", "xls", "csv", "json", "xml", "html", "txt"],
           "md_convert expoe os 10 formatos de saida")

    if falhas:
        print(f"\n{len(falhas)} falha(s).")
        return 1
    print("\nTudo certo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
