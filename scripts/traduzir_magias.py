import sys
import time
import json

from core import supabase, ler_supabase
from main import gerar_json_com_gemini

LOTE = 5

PROMPT = """Você traduz e resume magias de D&D 5e para português do Brasil.
Para cada magia abaixo devolva:
- "description": UMA frase curta (até 15 palavras) com o efeito, no estilo "Amaldiçoa um alvo, causando dano extra."
- "mechanics": as regras principais em 1 a 3 frases curtas, com números e dados (dano, CD, duração, alvos) e, se houver, o efeito de usar um espaço de círculo maior.
Não invente regras e não omita números. Use os termos do D&D 5e em português (salvaguarda, espaço de magia, ação bônus). Não traduza o campo "name".
Responda SOMENTE com JSON: {"magias": [{"name": "...", "description": "...", "mechanics": "..."}]}

Magias:
%s
"""


def pendentes():
    vistos, itens, inicio = set(), [], 0
    while True:
        lote = ler_supabase(
            supabase.table("spells").select("name,description,mechanics")
            .eq("traduzida", False).range(inicio, inicio + 999)
        ).data or []
        for linha in lote:
            if linha["name"] not in vistos:
                vistos.add(linha["name"])
                itens.append(linha)
        if len(lote) < 1000:
            return itens
        inicio += 1000


def traduzir(lote):
    texto = "\n\n".join(
        f"NOME: {m['name']}\nTEXTO: {m['description']}\nEM CÍRCULO MAIOR: {m['mechanics'] or '—'}"
        for m in lote
    )
    resposta = gerar_json_com_gemini(PROMPT % texto)
    if not isinstance(resposta, dict):
        raise ValueError("resposta inválida da IA")
    return {
        str(i.get("name")).strip().lower(): i
        for i in resposta.get("magias", []) if isinstance(i, dict)
    }

def traduzir_seguro(lote):
    for _ in range(2):
        try:
            return traduzir(lote)
        except json.JSONDecodeError:
            time.sleep(3)
    if len(lote) > 1:
        saida = {}
        for m in lote:
            saida.update(traduzir_seguro([m]))
        return saida
    print("falhou:", lote[0]["name"])
    return {}

if __name__ == "__main__":
    teste = "--teste" in sys.argv
    fila = pendentes()
    tamanho = 3 if teste else LOTE
    if teste:
        fila = fila[:3]
    print(len(fila), "magias para traduzir")

    for i in range(0, len(fila), tamanho):
        lote = fila[i:i + tamanho]
        try:
            traduzidas = traduzir_seguro(lote)
        except Exception as e:
            print("Parando:", type(e).__name__, str(e)[:200])
            if "429" in str(e):
                print("Limite diário da IA. Rode de novo amanhã: continua de onde parou.")
            break

        for m in lote:
            t = traduzidas.get(m["name"].strip().lower())
            if not t or not t.get("description") or not t.get("mechanics"):
                print("sem tradução:", m["name"])
                continue
            if teste:
                print(f"\n{m['name']}\n  {t['description']}\n  {t['mechanics']}")
                continue
            supabase.table("spells").update({
                "description": t["description"],
                "mechanics": t["mechanics"],
                "description_en": m["description"],
                "mechanics_en": m["mechanics"],
                "traduzida": True,
            }).eq("name", m["name"]).eq("traduzida", False).execute()
        print(f"{min(i + tamanho, len(fila))}/{len(fila)}")
        time.sleep(4)