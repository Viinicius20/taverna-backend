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

_ROTULOS = {
    "background": r"antecedente|background",
    "alignment": r"alinhamento|alignment",
    "race": r"ra[cç]a|esp[eé]cie|species|race",
}

_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.*)$")
_TITULO = re.compile(
    r"^[\s#*_>]*(?:magias?|feiti[cç]os?|spells?|truques?|cantrips?)\b", re.IGNORECASE
)


def _candidatos_de_secao(descricao):
    saida, dentro, viu_item = [], False, False
    for linha in (descricao or "").splitlines():
        texto = linha.strip()
        eh_titulo = (
            _TITULO.match(linha) and not _BULLET.match(linha)
            and len(texto) <= 50 and not texto.endswith(".")
        )
        if eh_titulo:
            dentro, viu_item = True, False
            continue
        if not dentro or not texto:
            continue
        m = _BULLET.match(linha)
        if not m:
            if viu_item:
                dentro = False
            continue
        viu_item = True
        bruto = m.group(1).strip().strip("*_ ")
        nome = re.split(r"\s+[(\[—–-]\s*|:\s*|,\s*", bruto, maxsplit=1)[0]
        nome = nome.strip(' *_."“”')
        if 3 <= len(nome) <= 60:
            saida.append(nome)
    return saida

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

def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", t.lower())).strip()


def _candidatos(descricao):
    brutos = _candidatos_de_secao(descricao)
    for trecho in _CUE.findall(descricao or ""):
        brutos.extend([trecho] + _SEPARADORES.split(trecho))
    vistos, saida = set(), []
    for parte in brutos:
        nome = _ARTIGOS.sub("", parte.strip())
        if len(nome) < 3 or len(nome) > 60:
            continue
        chave = _norm(nome)
        if chave and chave not in vistos:
            vistos.add(chave)
            saida.append(nome)
    return saida[:12]


def _procurar(nome):
    limpo = re.sub(r"[%_]", "", nome).strip()
    variantes = [limpo] + ([limpo[:-1]] if limpo.lower().endswith("s") else [])
    for v in variantes:
        res = ler_supabase(
            supabase.table("spells").select("*").ilike("name", v).limit(1)
        )
        if res.data:
            return res.data[0]
    return None


def magias_citadas_na_descricao(descricao):
    achadas, nomes = [], set()
    for candidato in _candidatos(descricao):
        try:
            linha = _procurar(candidato)
        except Exception as e:
            print(f"AVISO magias da descrição: {e}")
            continue
        if not linha or _norm(linha.get("name")) in nomes:
            continue
        nomes.add(_norm(linha.get("name")))
        achadas.append({k: linha.get(k) for k in CAMPOS_MAGIA if linha.get(k) is not None})
    return achadas