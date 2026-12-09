ARQUETIPOS_POR_CLASSE = {
    "Guerreiro": {"nivel": 3, "arquetipos": ["Campeão", "Cavaleiro Arcano", "Mestre de Batalha", "Cavaleiro Eldritch", "Samurai", "Lutador", "Cavaleiro Rúnico", "Guerreiro Psíquico", "Cavaleiro do Eco",]},
    "Fighter": {"nivel": 3, "arquetipos": ["Champion", "Arcane Archer", "Battle Master", "Eldritch Knight", "Samurai", "Psi Warrior", "Rune Knight", "Cavalier", "Echo Knight",]},

    "Monge": {"nivel": 3, "arquetipos": ["Guerreiro da Mão Aberta", "Sombra", "Elemento", "Alma do Sol", "Punho Bêbado", "Kensei", "Caminho da Misericórdia", "Caminho do Eu Astral",]},
    "Monk": {"nivel": 3, "arquetipos": ["Open Hand", "Shadow", "Four Elements", "Sun Soul", "Drunken Master", "Kensei", "Way of Mercy", "Way of the Astral Self",]},

    "Ladino": {"nivel": 3, "arquetipos": ["Trapaceiro Arcano", "Assassino", "Ladrão", "Swashbuckler", "Inquisidor", "Fantasma", "Espadachim da Alma", "Batedor", "Mestre da Intriga",]},
    "Rogue": {"nivel": 3, "arquetipos": ["Arcane Trickster", "Assassin", "Thief", "Swashbuckler", "Inquisitive", "Phantom", "Soulknife", "Scout", "Mastermind",]},

    "Mago": {"nivel": 2, "arquetipos": ["Evocação", "Abjuração", "Ilusão", "Necromancia", "Adivinhação", "Transmutação", "Encantamento", "Conjuração", "Ordem dos Escribas", "Cantor de Espadas"]},
    "Wizard": {"nivel": 2, "arquetipos": ["Evocation", "Abjuration", "Illusion", "Necromancy", "Divination", "Transmutation", "Enchantment", "Conjuration", "Order of Scribes", "Bladesinging"]},

    "Clérigo": {"nivel": 1, "arquetipos": ["Vida", "Luz", "Conhecimento", "Guerra", "Natureza", "Tempestade", "Enganação", "Morte", "Paz", "Crepúsculo"]},
    "Cleric": {"nivel": 1, "arquetipos": ["Life", "Light", "Knowledge", "War", "Nature", "Tempest", "Trickery", "Death", "Peace", "Twilight"]},

    "Bardo": {"nivel": 3, "arquetipos": ["Colégio do Saber", "Colégio do Valor", "Colégio da Criação", "Colégio da Eloquência", "Colégio dos Sussurros"]},
    "Bard": {"nivel": 3, "arquetipos": ["College of Lore", "College of Valor", "College of Creation", "College of Eloquence", "College of Whispers"]},

    "Bruxo": {"nivel": 1, "arquetipos": ["Arquifada", "Ancião", "Diabo", "Gólem", "Celestial", "Lâmina Amaldiçoada"]},
    "Warlock": {"nivel": 1, "arquetipos": ["Archfey", "Great Old One", "Fiend", "Hexblade", "Celestial", "Undying"]},

    "Paladino": {"nivel": 3, "arquetipos": ["Devoção", "Vingança", "Ancestral", "Glória", "Conquista", "Redenção"]},
    "Paladin": {"nivel": 3, "arquetipos": ["Devotion", "Vengeance", "Ancients", "Glory", "Conquest", "Redemption"]},

    "Druida": {"nivel": 2, "arquetipos": ["Círculo da Lua", "Círculo da Terra", "Círculo dos Sonhos", "Círculo do Pastor", "Círculo das Estrelas"]},
    "Druid": {"nivel": 2, "arquetipos": ["Circle of the Moon", "Circle of the Land", "Circle of Dreams", "Circle of the Shepherd", "Circle of Stars"]},

    "Patrulheiro": {"nivel": 3, "arquetipos": ["Caçador", "Mestre das Bestas", "Deslizador Horizonte", "Andarilho Feérico", "Enxameador"]},
    "Ranger": {"nivel": 3, "arquetipos": ["Hunter", "Beast Master", "Gloom Stalker", "Fey Wanderer", "Swarmkeeper"]},

    "Feiticeiro": {"nivel": 1, "arquetipos": ["Origem Dracônica", "Magia Selvagem", "Alma Divina", "Sombra", "Mente Aberrante", "Alma Mecânica"]},
    "Sorcerer": {"nivel": 1, "arquetipos": ["Draconic Bloodline", "Wild Magic", "Divine Soul", "Shadow Magic", "Aberrant Mind", "Clockwork Soul"]},

    "Bárbaro": {"nivel": 3, "arquetipos": ["Berserker", "Totem", "Zealot", "Storm Herald", "Magia Selvagem", "Fera Ancestral"]},
    "Barbarian": {"nivel": 3, "arquetipos": ["Berserker", "Totem Warrior", "Zealot", "Storm Herald", "Wild Magic", "Beast"]},
}

NIVEIS_ASI_PADRAO = (4, 8, 12, 16, 19)

CLASSES_PROGRESSION = {
    "fighter": ("Guerreiro", (4, 6, 8, 12, 14, 16, 19)),
    "rogue": ("Ladino", (4, 8, 10, 12, 16, 19)),
    "monk": ("Monge", NIVEIS_ASI_PADRAO),
    "wizard": ("Mago", NIVEIS_ASI_PADRAO),
    "cleric": ("Clérigo", NIVEIS_ASI_PADRAO),
    "bard": ("Bardo", NIVEIS_ASI_PADRAO),
    "warlock": ("Bruxo", NIVEIS_ASI_PADRAO),
    "paladin": ("Paladino", NIVEIS_ASI_PADRAO),
    "druid": ("Druida", NIVEIS_ASI_PADRAO),
    "ranger": ("Patrulheiro", NIVEIS_ASI_PADRAO),
    "sorcerer": ("Feiticeiro", NIVEIS_ASI_PADRAO),
    "barbarian": ("Bárbaro", NIVEIS_ASI_PADRAO),
    "artificer": ("Artífice", NIVEIS_ASI_PADRAO),
}

CLASSE_POR_NOME = {
    nome.casefold(): chave
    for chave, (nome_pt, _) in CLASSES_PROGRESSION.items()
    for nome in (chave, nome_pt)
}


def niveis_asi(classe: str):
    chave = CLASSE_POR_NOME.get(classe.strip().casefold())
    return CLASSES_PROGRESSION[chave][1] if chave else NIVEIS_ASI_PADRAO