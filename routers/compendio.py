import re
import unicodedata
import json
from typing import Literal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query
from ia import gerar_texto_com_gemini
from auth import usuario_atual
from core import supabase

router = APIRouter(
    prefix="/compendio",
    dependencies=[Depends(usuario_atual)],
)

FONTES = {
    "2014": {
        "nome": "SRD 5.1",
        "url": "https://media.wizards.com/2023/downloads/dnd/SRD_CC_v5.1.pdf",
    },
    "2024": {
        "nome": "SRD 5.2.1",
        "url": "https://media.dndbeyond.com/compendium-images/srd/5.2/SRD_CC_v5.2.1.pdf",
    },
}


@router.get("")
def consultar_compendio(
    edicao: Literal["2014", "2024"] = "2024",
    q: str = Query(default="", max_length=80),
    categoria: str | None = Query(default=None, max_length=30),
    slug: str | None = Query(default=None, max_length=80),
    classe: str | None = Query(default=None, max_length=40),
    nivel_de: int | None = Query(default=None, ge=0, le=20),
    nivel_ate: int | None = Query(default=None, ge=1, le=20),
    limite: int = Query(default=30, ge=1, le=100),
):
    termo = unicodedata.normalize("NFKD", q.casefold())
    termo = termo.encode("ascii", "ignore").decode("ascii")
    termo = re.sub(r"[^a-z0-9 -]+", " ", termo)
    termo = " ".join(termo.split())

    consulta = supabase.table("compendio_regras").select(
        "edicao,slug,nome,nome_original,categoria,classe,nivel_classe,"
        "secao_fonte,descricao,mecanica"
    ).eq("edicao", edicao)

    if categoria:
        consulta = consulta.eq("categoria", categoria)
    if slug:
        consulta = consulta.eq("slug", slug)
    if termo:
        consulta = consulta.ilike("busca", f"%{termo}%")
    if classe:
        consulta = consulta.eq("classe", classe.strip().lower())
    if nivel_de is not None:
        consulta = consulta.gt("nivel_classe", nivel_de)
    if nivel_ate is not None:
        consulta = consulta.lte("nivel_classe", nivel_ate)

    linhas = consulta.order("nome").order("slug").limit(limite).execute().data or []

    return {
        "data": linhas,
        "fonte": {
            **FONTES[edicao],
            "autor": "Wizards of the Coast LLC",
            "licenca": "CC BY 4.0",
            "licenca_url": "https://creativecommons.org/licenses/by/4.0/legalcode",
            "alteracoes": "Resumos adaptados para português e mecânicas estruturadas em JSON.",
        },
    }

def normalizar_termo_srd(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def resolver_termo_srd(edicao: str, termo: str) -> str:
    # Preserva frases com aspas e operadores digitados na busca oficial.
    if any(sinal in termo for sinal in ('"', '-', ':')) or re.search(
        r"\bor\b", termo, re.IGNORECASE
    ):
        return termo

    chave = normalizar_termo_srd(termo)
    if len(chave) < 3:
        return termo

    cartoes = (
        supabase.table("compendio_regras")
        .select("nome,nome_original")
        .eq("edicao", edicao)
        .ilike("busca", f"%{chave}%")
        .limit(50)
        .execute().data or []
    )

    exatos = set()
    prefixos = set()

    for cartao in cartoes:
        nome_pt = normalizar_termo_srd(cartao["nome"])
        nome_en = cartao["nome_original"].strip()
        if nome_pt == chave:
            exatos.add(nome_en)
        elif nome_pt.startswith(f"{chave} "):
            prefixos.add(nome_en)

    candidatos = exatos or prefixos
    if len(candidatos) == 1:
        nome_en = next(iter(candidatos)).replace('"', '')
        return f'"{nome_en}"'

    return termo

@router.get("/srd")
def consultar_srd(
    edicao: Literal["2014", "2024"] = "2024",
    q: str = Query(min_length=2, max_length=80),
):
    termo = resolver_termo_srd(edicao, q.strip())
    linhas = (
        supabase.rpc("buscar_paginas_srd", {
            "p_edicao": edicao,
            "p_termo": termo,
        }).execute().data or []
        if len(termo) >= 2 else []
    )

    return {
        "data": linhas,
        "fonte": FONTES[edicao],
    }

class PerguntaOraculo(BaseModel):
    edicao: Literal["2014", "2024"]
    assunto: str = Field(min_length=2, max_length=80)
    pergunta: str = Field(min_length=5, max_length=500)


@router.post("/oraculo")
def perguntar_oraculo(req: PerguntaOraculo):
    assunto = req.assunto.strip()
    pergunta = req.pergunta.strip()

    if len(assunto) < 2 or len(pergunta) < 5:
        raise HTTPException(400, "Preencha a regra e a pergunta.")

    termo = resolver_termo_srd(req.edicao, assunto)
    paginas = supabase.rpc("buscar_paginas_srd", {
        "p_edicao": req.edicao,
        "p_termo": termo,
    }).execute().data or []

    paginas = paginas[:3]
    if not paginas:
        raise HTTPException(404, "Nenhuma referência encontrada. Tente o nome em inglês.")

    trechos = "\n\n".join(
        f"[Página {p['pagina']}]\n{p['texto']}"
        for p in paginas
    )

    prompt = f"""
Responda em português à dúvida sobre D&D {req.edicao}.

Regra ou magia selecionada: {assunto}
Termo usado para localizar a regra no SRD: {termo}
Pergunta do jogador: {pergunta}

Quando o jogador disser "posso usar" ou se referir à habilidade sem nomeá-la,
interprete a pergunta como sendo sobre a regra selecionada acima.

Comece pela resposta direta. Explique a condição ou exceção relevante e cite
apenas a página que sustenta a resposta. Se os trechos não forem suficientes,
diga qual informação falta. Use texto simples, em até dois parágrafos curtos.

Trechos do SRD:
{trechos}
"""

    try:
        resposta = gerar_texto_com_gemini(prompt)
    except Exception as erro:
        raise HTTPException(502, "O Oráculo não conseguiu responder agora.") from erro

    if isinstance(resposta, str):
        resposta = resposta.strip()
        if resposta.startswith("```") and resposta.endswith("```"):
            _, _, resposta = resposta.partition("\n")
            resposta = resposta.removesuffix("```").strip()

        if resposta.startswith("{"):
            try:
                resposta = json.loads(resposta)
            except json.JSONDecodeError as erro:
                raise HTTPException(502, "O Oráculo devolveu uma resposta inválida.") from erro

    if isinstance(resposta, dict):
        resposta = resposta.get("resposta")

    if not isinstance(resposta, str) or not resposta.strip():
        raise HTTPException(502, "O Oráculo devolveu uma resposta vazia.")

    resposta = resposta.strip()

    fonte = FONTES[req.edicao]
    return {
        "resposta": resposta,
        "referencias": [
            {
                "pagina": p["pagina"],
                "nome": fonte["nome"],
                "url": f"{fonte['url'].split('#')[0]}#page={p['pagina']}",
            }
            for p in paginas
        ],
    }