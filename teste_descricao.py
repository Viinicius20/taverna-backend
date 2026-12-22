from talentos_descricao import talentos_citados_na_descricao

texto = """
**TALENTOS**
- Charlatão: Habilidoso (talento de origem)
- Bruxo 4: Conjurador de Guerra (War Caster)
"""
print([t["nome"] for t in talentos_citados_na_descricao(texto, "2024")])