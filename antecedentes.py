import re
import unicodedata

HABILIDADE_DA_PERICIA = {
    "acrobatics": "dex", "animal_handling": "wis", "arcana": "int", "athletics": "str",
    "deception": "cha", "history": "int", "insight": "wis", "intimidation": "cha",
    "investigation": "int", "medicine": "wis", "nature": "int", "perception": "wis",
    "performance": "cha", "persuasion": "cha", "religion": "int",
    "sleight_of_hand": "dex", "stealth": "dex", "survival": "wis",
}

_DADOS = [
    (("acolyte", "acolito"), ["insight", "religion"], None),
    (("artisan", "artesao"), ["investigation", "persuasion"], None),
    (("charlatan", "charlatao"), ["deception", "sleight_of_hand"], "skilled"),
    (("criminal", "criminoso"), ["sleight_of_hand", "stealth"], "alert"),
    (("entertainer", "artista", "animador"), ["acrobatics", "performance"], None),
    (("farmer", "fazendeiro", "agricultor"), ["animal_handling", "nature"], None),
    (("guard", "guarda"), ["athletics", "perception"], "alert"),
    (("guide", "guia"), ["stealth", "survival"], None),
    (("hermit", "eremita"), ["medicine", "religion"], "healer"),
    (("merchant", "mercador"), ["animal_handling", "persuasion"], None),
    (("noble", "nobre"), ["history", "persuasion"], "skilled"),
    (("sage", "sabio"), ["arcana", "history"], None),
    (("sailor", "marinheiro"), ["acrobatics", "perception"], None),
    (("scribe", "escriba"), ["investigation", "perception"], "skilled"),
    (("soldier", "soldado"), ["athletics", "intimidation"], "savage-attacker"),
    (("wayfarer", "viajante", "andarilho"), ["insight", "stealth"], None),
]

ANTECEDENTES_2024 = {
    nome: {"pericias": pericias, "talento": talento}
    for nomes, pericias, talento in _DADOS
    for nome in nomes
}


def garantir_pericias(ficha, pericias):
    atributos = ficha.get("attributes") or ficha.get("atributos") or {}
    combate = ficha.get("combat") or {}
    prof = int(combate.get("proficiency_bonus") or combate.get("proficiency") or 2)
    da_ficha = ficha.setdefault("skills", {})
    if not isinstance(da_ficha, dict):
        return
    for pericia in pericias:
        valor = atributos.get(HABILIDADE_DA_PERICIA[pericia])
        if valor is None:
            continue
        try:
            minimo = (int(valor) - 10) // 2 + prof
            if int(da_ficha.get(pericia, 0)) < minimo:
                da_ficha[pericia] = minimo
        except (TypeError, ValueError):
            continue