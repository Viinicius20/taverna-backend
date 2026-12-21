PACTO_5E = {  # nível de bruxo: (espaços, círculo)
    1: (1, 1), 2: (2, 1), 3: (2, 2), 4: (2, 2), 5: (2, 3), 6: (2, 3),
    7: (2, 4), 8: (2, 4), 9: (2, 5), 10: (2, 5), 11: (3, 5), 12: (3, 5),
    13: (3, 5), 14: (3, 5), 15: (3, 5), 16: (3, 5), 17: (4, 5), 18: (4, 5),
    19: (4, 5), 20: (4, 5),
}
ARCANA_MISTICA = {11: 6, 13: 7, 15: 8, 17: 9}  # nível de bruxo: círculo da magia
INVOCACOES = {
    "2014": {2: 2, 5: 3, 7: 4, 9: 5, 12: 6, 15: 7, 18: 8},
    "2024": {1: 1, 2: 3, 5: 5, 7: 6, 9: 7, 12: 8, 15: 9, 18: 10},
}

CHAVES_ALTERNATIVAS = {
    "name": ("nome", "Nome", "Name"),
    "race": ("raca", "raça", "especie", "espécie", "Race"),
    "background": ("antecedente", "Background"),
    "alignment": ("alinhamento", "Alignment"),
    "level": ("nivel", "nível", "Level"),
}


def normalizar_ficha(ficha):
    for padrao, alternativas in CHAVES_ALTERNATIVAS.items():
        if not ficha.get(padrao):
            for alt in alternativas:
                if ficha.get(alt):
                    ficha[padrao] = ficha.pop(alt)
                    break
    for classe in ficha.get("classes") or []:
        if isinstance(classe, dict) and not classe.get("name"):
            for alt in ("nome", "class", "classe", "Name"):
                if classe.get(alt):
                    classe["name"] = classe.pop(alt)
                    break
    return ficha

def _por_nivel(tabela, nivel):
    chaves = [k for k in tabela if k <= nivel]
    return tabela[max(chaves)] if chaves else 0


def progressao_bruxo(nivel, ruleset="2014"):
    nivel = max(0, min(20, int(nivel or 0)))
    if nivel == 0:
        return None
    espacos, circulo = PACTO_5E[nivel]
    return {
        "espacos": espacos,
        "circulo": circulo,
        "arcana": sorted(c for n, c in ARCANA_MISTICA.items() if n <= nivel),
        "invocacoes_max": _por_nivel(INVOCACOES.get(str(ruleset), INVOCACOES["2014"]), nivel),
        "tem_dadiva": str(ruleset) == "2014" and nivel >= 3,
    }

def aplicar_pacto(ficha):
    classes = ficha.get("classes") or []
    nivel = sum(
        int(c.get("level") or 0)
        for c in classes
        if str(c.get("name") or "").strip().casefold() in {"bruxo", "warlock"}
    )
    prog = progressao_bruxo(nivel, ficha.get("ruleset") or "2014")
    if not prog:
        return

    sc = ficha.get("spellcasting")
    if not isinstance(sc, dict):
        sc = ficha["spellcasting"] = {}
    reservas = sc.get("espacos_compartilhados")
    if not isinstance(reservas, dict):
        reservas = sc["espacos_compartilhados"] = {}

    atual = reservas.get("pacto") if isinstance(reservas.get("pacto"), dict) else {}
    reservas["pacto"] = {
        **atual,
        "total": prog["espacos"],
        "circulo": prog["circulo"],
        "usados": min(int(atual.get("usados") or 0), prog["espacos"]),
    }