# -*- coding: utf-8 -*-
"""Smoke test do app.py via AppTest: roda nos dois modos e exige zero excecao.

Uso: pip install streamlit && python scripts/test_app_smoke.py
Sem markitdown instalado, o modo padrao cai no aviso gracioso existente
(st.error + st.stop) — que tambem nao pode lancar excecao.
"""
from __future__ import annotations

import os
import sys

from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def main() -> int:
    at = AppTest.from_file(APP, default_timeout=120).run()
    if at.exception:
        print(f"FALHA modo padrao: {at.exception[0].value}")
        return 1
    if not at.radio:
        print("FALHA modo padrao: radio de direcao ausente")
        return 1

    at.radio[0].set_value("Markdown (.md) → Arquivo").run()
    if at.exception:
        print(f"FALHA modo reverso: {at.exception[0].value}")
        return 1
    if len(at.file_uploader) != 1:
        print(f"FALHA modo reverso: esperado 1 uploader de .md, veio {len(at.file_uploader)}")
        return 1

    print("ok   app.py roda nos dois modos sem excecao")
    return 0


if __name__ == "__main__":
    sys.exit(main())
