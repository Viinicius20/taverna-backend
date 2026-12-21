from talentos_descricao import talentos_citados_na_descricao

texto = """
Talentos: War Caster

**TALENTOS**
- Alerta
"""
print([t["nome"] for t in talentos_citados_na_descricao(texto, "2024")])