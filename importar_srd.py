import json
import sys

from core import supabase, ler_supabase

CLASSES = {"Bard", "Cleric", "Druid", "Paladin", "Ranger", "Sorcerer", "Warlock", "Wizard"}


def existentes():
    achados, inicio = set(), 0
    while True:
        lote = ler_supabase(
            supabase.table("spells").select("name,class_name").range(inicio, inicio + 999)
        ).data or []
        achados.update((l["name"].strip().lower(), l["class_name"]) for l in lote)
        if len(lote) < 1000:
            return achados
        inicio += 1000


def linhas_novas(srd, ja_tem):
    novas = []
    for m in srd:
        duracao = m.get("duration") or ""
        if m.get("concentration") == "yes" and not duracao.lower().startswith("concentration"):
            duracao = f"Concentration, {duracao}"
        for classe in [c.strip() for c in (m.get("dnd_class") or "").split(",")]:
            if classe not in CLASSES or (m["name"].strip().lower(), classe) in ja_tem:
                continue
            novas.append({
                "name": m["name"],
                "level": m["level_int"],
                "school": m["school"],
                "class_name": classe,
                "description": m["desc"],
                "mechanics": m.get("higher_level") or "",
                "range": m["range"],
                "duration": duracao,
                "components": m["components"],
                "is_homebrew": False,
            })
    return novas


if __name__ == "__main__":
    aplicar = "--aplicar" in sys.argv
    with open("srd_magias.json", encoding="utf-8") as f:
        srd = json.load(f)

    novas = linhas_novas(srd, existentes())
    por_classe = {}
    for n in novas:
        por_classe[n["class_name"]] = por_classe.get(n["class_name"], 0) + 1
    print(f"{len(novas)} linhas novas:", dict(sorted(por_classe.items())))
    print("exemplo:", {k: (str(v)[:60]) for k, v in novas[0].items()} if novas else "nada")

    if not aplicar:
        print("Simulação. Para gravar: python importar_srd.py --aplicar")
    else:
        for i in range(0, len(novas), 100):
            supabase.table("spells").insert(novas[i:i + 100]).execute()
        print("Gravado.")