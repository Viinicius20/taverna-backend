import re

from core import supabase, ler_supabase
from magias_descricao import _norm, _BULLET

_TITULO = re.compile(r"^[\s#*_>]*(?:talentos?|feats?)\b", re.IGNORECASE)
_INLINE = re.compile(
    r"^[\s\-\*•]*(?:talentos?|feats?)\**\s*:\s*\**\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
_SEP = re.compile(r",|;|\be\b|\band\b", re.IGNORECASE)
_VAZIOS = {"nenhum", "nenhuma", "none", "n a", "na", "nada"}


def _partes(bruto):
    bruto = bruto.strip().strip("*_ ")
    pedacos = re.split(r"\s*[:—–]\s*|\s+-\s+", bruto)
    pedacos += re.findall(r"\(([^)]*)\)", bruto)
    limpos = []
    for p in pedacos:
        p = re.sub(r"\([^)]*\)", "", p).strip(' *_."“”')
        if 3 <= len(p) <= 60:
            limpos.append(p)
    return limpos


def _candidatos_talentos(descricao):
    saida = []

    for trecho in _INLINE.findall(descricao or ""):
        for parte in _SEP.split(trecho):
            saida.extend(_partes(parte))

    dentro, viu_item = False, False
    for linha in (descricao or "").splitlines():
        texto = linha.strip()
        titulo = texto.rstrip(" :*")
        eh_titulo = (
            _TITULO.match(linha) and not _BULLET.match(linha)
            and len(titulo) <= 50 and ":" not in titulo and not titulo.endswith(".")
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
        saida.extend(_partes(m.group(1)))

    return [n for n in saida if _norm(n) not in _VAZIOS]


def talentos_citados_na_descricao(descricao, edicao, ignorar_slugs=()):
    candidatos = _candidatos_talentos(descricao)
    if not candidatos:
        return []

    try:
        linhas = ler_supabase(
            supabase.table("compendio_regras")
            .select("slug,nome,nome_original,descricao")
            .eq("edicao", str(edicao)).eq("categoria", "talento")
        ).data or []
    except Exception as e:
        print(f"AVISO talentos da descrição: {e}")
        linhas = []

    indice = {}
    for linha in linhas:
        for chave in (linha.get("nome"), linha.get("nome_original"),
                      str(linha.get("slug") or "").replace("-", " ")):
            if chave:
                indice.setdefault(_norm(chave), linha)

    achados, vistos = [], set()
    for nome in candidatos:
        chave = _norm(nome)
        linha = indice.get(chave) or indice.get(chave.rstrip("s"))
        if linha:
            if linha["slug"] in ignorar_slugs or linha["slug"] in vistos:
                continue
            vistos.add(linha["slug"])
            achados.append({
                "slug": linha["slug"],
                "nome": linha.get("nome") or nome,
                "descricao": linha.get("descricao") or "",
                "edicao_fonte": str(edicao),
            })
            achados, vistos = [], set()
            for nome in candidatos:
                chave = _norm(nome)
                linha = indice.get(chave) or indice.get(chave.rstrip("s"))
                if not linha:
                    continue
                if linha["slug"] in ignorar_slugs or linha["slug"] in vistos:
                    continue
                vistos.add(linha["slug"])
                achados.append({
                    "slug": linha["slug"],
                    "nome": linha.get("nome") or nome,
                    "descricao": linha.get("descricao") or "",
                    "edicao_fonte": str(edicao),
                })

    def talento_do_compendio(slug, edicao="2024"):
        try:
            linhas = ler_supabase(
                supabase.table("compendio_regras")
                .select("slug,nome,descricao")
                .eq("edicao", str(edicao)).eq("categoria", "talento").eq("slug", slug)
                .limit(1)
            ).data or []
        except Exception as e:
            print(f"AVISO talento do antecedente: {e}")
            return None
        if not linhas:
            return None
        linha = linhas[0]
        return {
            "slug": linha["slug"],
            "nome": linha["nome"],
            "descricao": linha.get("descricao") or "",
            "edicao_fonte": str(edicao),
        }
    return achados