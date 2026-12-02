import argparse
import os
import re
import unicodedata
from pathlib import Path
from dotenv import dotenv_values
from pypdf import PdfReader
from supabase import create_client

PDFS = {
    "2014": ("5.1", 403, 3),
    "2024": ("5.2.1", 364, 5),
}


def extrair_texto(pagina):
    texto = unicodedata.normalize("NFKC", pagina.extract_text() or "")
    texto = texto.replace("\r", " ")
    texto = re.sub(r"(?<=\w)[ \t]*-[ \t]*\n[ \t]*(?=[a-z])", "", texto)
    texto = re.sub(r"[ \t]+", " ", texto)
    return texto.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("edicao", choices=PDFS)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()

    versao, total, primeira_pagina = PDFS[args.edicao]
    pdf = PdfReader(args.pdf)
    capa = " ".join(extrair_texto(pdf.pages[0]).split())

    if len(pdf.pages) != total or f"System Reference Document {versao}" not in capa:
        parser.error(f"O arquivo não corresponde ao PDF do SRD {versao} esperado.")

    env_path = Path(__file__).resolve().parents[1] / ".env"
    config = dotenv_values(env_path, encoding="utf-8-sig") if env_path.is_file() else {}

    url = os.getenv("SUPABASE_URL") or config.get("SUPABASE_URL")
    chave = config.get("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_SERVICE_KEY")

    if not url or not chave:
        parser.error(
            f".env procurado em: {env_path} | "
            f"arquivo existe: {env_path.is_file()} | "
            f"URL encontrada: {bool(url)} | chave encontrada: {bool(chave)}"
        )

    linhas = []
    for numero, pagina in enumerate(pdf.pages, start=1):
        if numero < primeira_pagina:
            continue
        texto = extrair_texto(pagina)
        if not texto:
            raise RuntimeError(f"A página {numero} saiu sem texto. Importação interrompida.")
        linhas.append({"edicao": args.edicao, "pagina": numero, "texto": texto})

    banco = create_client(url, chave)
    for inicio in range(0, len(linhas), 25):
        lote = linhas[inicio:inicio + 25]
        banco.table("compendio_srd_paginas").upsert(
            lote, on_conflict="edicao,pagina"
        ).execute()
        print(f"{inicio + len(lote)}/{len(linhas)} páginas gravadas")

    print(f"SRD {versao} importado.")


if __name__ == "__main__":
    main()