from magias_descricao import _entradas_de_secao, magias_citadas_na_descricao

texto = """
**MAGIAS**
Use os nomes em inglês para identificar as magias no banco de dados e exiba os nomes e as descrições em português brasileiro. Mantenha a origem de cada magia para evitar duplicatas.
Truques de Bruxo:
- Eldritch Blast (Rajada Mística)
- Mage Hand (Mãos Mágicas)
- Minor Illusion (Ilusão Menor)
Truque de Aasimar:
- Light (Luz)
Seis magias preparadas de Bruxo:
- 1º círculo: Armor of Agathys e Hex.
- 2º círculo: Mirror Image e Misty Step.
- 3º círculo: Counterspell e Spirit Shroud.
Seis magias sempre preparadas pelo patrono, conforme o D20Hero:
- 1º círculo: Bane e Ray of Sickness.
- 2º círculo: Blindness/Deafness e Phantasmal Force.
- 3º círculo: Speak with Dead e Summon Undead.
Magia concedida por invocação:
- Mage Armor, à vontade e apenas em si mesmo, sem gastar espaço. - Pact Magic: dois espaços de magia de 3º círculo.
- Magical Cunning: uma vez por descanso longo, um ritual de 1 minuto permite recuperar um espaço de pacto gasto.
**INVOCAÇÕES MÍSTICAS**
- Pact of the Blade (Pacto da Lâmina): use uma ação bônus para conjurar a espada de pacto.
- Agonizing Blast (Rajada Agonizante): vincule exclusivamente a Eldritch Blast.
"""

lidas = _entradas_de_secao(texto)
achadas = magias_citadas_na_descricao(texto)
nomes_achados = {m["name"] for m in achadas}
print("LIDAS:", [(e["nome"], e["origem"], e["condicao"]) for e in lidas])
print("ACHADAS:", [(m["name"], m.get("origem"), m.get("condicao_uso")) for m in achadas])
print("FALTARAM:", [e["nome"] for e in lidas if e["nome"] not in nomes_achados])