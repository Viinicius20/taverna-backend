import re
import unicodedata

from core import supabase, ler_supabase

CAMPOS_MAGIA = ("name", "level", "school", "description", "mechanics",
                "range", "duration", "components")

_CUE = re.compile(
    r"\b(?:magias?|feiti[cç]os?|spells?|conjura(?:r|s)?|lan[cç]a(?:r|s)?)\b\s*(?:de|como|:|-)?\s*([^.\n;]+)",
    re.IGNORECASE,
)
_SEPARADORES = re.compile(r",|;|\be\b|\band\b|\bou\b|\bor\b", re.IGNORECASE)
_ARTIGOS = re.compile(r"^(?:a|o|as|os|de|da|do|the)\s+", re.IGNORECASE)
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.*)$")
_TITULO = re.compile(
    r"^[\s#*_>]*(?:magias?|feiti[cç]os?|spells?|truques?|cantrips?)\b", re.IGNORECASE
)
_NEGRITO = re.compile(r"^\s*\*\*[^*]+\*\*\s*:?\s*$")
_CIRCULO = re.compile(r"^\d+\s*[ºo°]?\s*c[ií]rculo\s*:\s*(.+)$", re.IGNORECASE)
_USO = re.compile(
    r"(\d+|um|uma|dois|duas|tr[eê]s)\s*(?:vez(?:es)?|uso(?:s)?|/)\s*(?:por\s+)?descanso\s+(longo|curto)",
    re.IGNORECASE,
)
_NUM = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "três": 3}

_ROTULOS = {
    "background": r"antecedente|background",
    "alignment": r"alinhamento|alignment",
    "race": r"ra[cç]a|esp[eé]cie|species|race",
}


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", t.lower())).strip()


def _origem_do_titulo(titulo):
    t = titulo.strip().strip("*_# :").split(",")[0]
    partes = re.split(r"\s+(?:de|do|da|dos|das|pelo|pela|por)\s+", t, flags=re.IGNORECASE)
    if len(partes) < 2:
        return None
    origem = partes[-1].strip(" .")
    return origem[:1].upper() + origem[1:] if origem else None


def _usos_da_condicao(condicao, origem):
    m = _USO.search(condicao or "")
    if not m:
        return None
    bruto = m.group(1).lower()
    total = int(bruto) if bruto.isdigit() else _NUM.get(bruto, 1)
    return {
        "total": total,
        "usados": 0,
        "fonte": origem or "",
        "recarga": f"Descanso {m.group(2).lower()}",
    }


def _quebrar_bullet(corpo):
    corpo = corpo.split(". - ")[0].strip().strip("*_ ")
    nome = re.split(r"\s*[(\[,:]|\s+[—–-]\s+", corpo, maxsplit=1)[0]
    resto = corpo[len(nome):].strip()
    candidatos = [m for m in re.findall(r"\(([^)]*)\)", resto)]
    sem_par = re.sub(r"\([^)]*\)", "", resto).lstrip(" ,:—–-").strip(" .")
    if sem_par:
        candidatos.append(sem_par)
    condicao = None
    for c in candidatos:
        if _USO.search(c) or re.search(r"vontade|at will|sem gastar|ritual|concentra", c, re.IGNORECASE):
            condicao = c.strip(" .")
            break
    return nome.strip(' *_."“”'), condicao


def _entradas_de_secao(descricao):
    entradas, dentro, origem, viu_item = [], False, None, False
    for linha in (descricao or "").splitlines():
        texto = linha.strip()
        if not texto:
            continue
        m = _BULLET.match(linha)
        if not m:
            titulo = texto.rstrip("*_ ")
            if titulo.endswith(":") and len(titulo) <= 120 and (dentro or _TITULO.match(linha)):
                dentro, viu_item = True, False
                origem = _origem_do_titulo(titulo)
                continue
            if _TITULO.match(linha) and len(texto) <= 50 and not texto.endswith("."):
                dentro, viu_item, origem = True, False, None
                continue
            if dentro and _NEGRITO.match(linha):
                dentro = False
                continue
            if dentro and viu_item:
                dentro = False
            continue
        if not dentro:
            continue
        viu_item = True
        corpo = m.group(1).strip()
        circ = _CIRCULO.match(corpo.strip("*_ "))
        if circ:
            lista = circ.group(1).strip(" .")
            for parte in re.split(r",|\be\b|\band\b", lista):
                nome = parte.strip(' *_."“”')
                if 3 <= len(nome) <= 60:
                    entradas.append({"nome": nome, "origem": origem, "condicao": None})
            continue
        nome, condicao = _quebrar_bullet(corpo)
        if 3 <= len(nome) <= 60:
            entradas.append({"nome": nome, "origem": origem, "condicao": condicao})
    return entradas


def _nomes_inline(descricao):
    vistos, saida = set(), []
    for trecho in _CUE.findall(descricao or ""):
        for parte in [trecho] + _SEPARADORES.split(trecho):
            nome = _ARTIGOS.sub("", parte.strip())
            chave = _norm(nome)
            if 3 <= len(nome) <= 60 and chave and chave not in vistos:
                vistos.add(chave)
                saida.append(nome)
    return saida[:8]


def _candidatos(descricao):
    entradas = _entradas_de_secao(descricao)
    if entradas:
        return list(dict.fromkeys(e["nome"] for e in entradas))
    return _nomes_inline(descricao)


def _buscar_varias(nomes):
    variantes = []
    for n in nomes:
        limpo = re.sub(r'[%_*"\\]', "", n).strip()
        if not limpo:
            continue
        variantes.append(limpo)
        if limpo.lower().endswith("s"):
            variantes.append(limpo[:-1])
    filtro = ",".join(f'name.ilike."{v}"' for v in dict.fromkeys(variantes))
    linhas = ler_supabase(supabase.table("spells").select("*").or_(filtro)).data or []
    linhas.sort(key=lambda l: bool(l.get("is_homebrew")))
    por_nome = {}
    for linha in linhas:
        por_nome.setdefault(_norm(linha.get("name")), linha)
    return por_nome


def _buscar_uma_a_uma(nomes):
    por_nome = {}
    for n in nomes:
        limpo = re.sub(r"[%_]", "", n).strip()
        for v in [limpo] + ([limpo[:-1]] if limpo.lower().endswith("s") else []):
            try:
                res = ler_supabase(supabase.table("spells").select("*").ilike("name", v).limit(10))
            except Exception as e:
                print(f"AVISO magias da descrição: {e}")
                break
            if res.data:
                linha = sorted(res.data, key=lambda l: bool(l.get("is_homebrew")))[0]
                por_nome.setdefault(_norm(linha.get("name")), linha)
                break
    return por_nome


def magias_citadas_na_descricao(descricao):
    entradas = _entradas_de_secao(descricao)
    if not entradas:
        entradas = [{"nome": n, "origem": None, "condicao": None} for n in _nomes_inline(descricao)]
    if not entradas:
        return []

    nomes = list(dict.fromkeys(e["nome"] for e in entradas))
    try:
        por_nome = _buscar_varias(nomes)
    except Exception as e:
        print(f"AVISO magias da descrição (consulta única): {e}")
        por_nome = _buscar_uma_a_uma(nomes)

    achadas, indice = [], {}
    for e in entradas:
        chave = _norm(e["nome"])
        linha = por_nome.get(chave) or (por_nome.get(chave[:-1]) if chave.endswith("s") else None)
        if not linha:
            continue
        final = _norm(linha.get("name"))
        if final in indice:
            alvo = indice[final]
            if e["origem"] and e["origem"] not in (alvo.get("origem") or ""):
                alvo["origem"] = ", ".join(filter(None, [alvo.get("origem"), e["origem"]]))
            if e["condicao"] and not alvo.get("condicao_uso"):
                alvo["condicao_uso"] = e["condicao"]
                usos = _usos_da_condicao(e["condicao"], e["origem"])
                if usos:
                    alvo["usos_gratuitos"] = usos
            continue
        magia = {k: linha.get(k) for k in CAMPOS_MAGIA if linha.get(k) is not None}
        if e["origem"]:
            magia["origem"] = e["origem"]
        if e["condicao"]:
            magia["condicao_uso"] = e["condicao"]
            usos = _usos_da_condicao(e["condicao"], e["origem"])
            if usos:
                magia["usos_gratuitos"] = usos
        indice[final] = magia
        achadas.append(magia)
    return achadas


def campos_explicitos(descricao):
    achados = {}
    for campo, rotulo in _ROTULOS.items():
        m = re.search(
            rf"^[\s\-\*•]*(?:{rotulo})\**\s*:\s*\**\s*(.+)$",
            descricao or "", re.IGNORECASE | re.MULTILINE,
        )
        if not m:
            continue
        valor = re.split(r"\s*[\(\[]|\.\s", m.group(1).strip())[0].strip(' .*"“”')
        if 2 <= len(valor) <= 60:
            achados[campo] = valor
    return achados