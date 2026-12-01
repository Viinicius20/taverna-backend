from fastapi import APIRouter, Depends, HTTPException
from uuid import UUID
from auth import usuario_atual
from regras.dnd5e_2014 import ARQUETIPOS_POR_CLASSE
from regras.livros import LIVROS, OPCOES_REFERENCIADAS
from auth import dono_ou_mestre
from core import campanha_atual, ler_supabase, supabase
from regras.dnd5e_2014 import CLASSES_PROGRESSION, niveis_asi

router = APIRouter(tags=["livros"], dependencies=[Depends(usuario_atual)])

def dados_livro(livro_id, livro):
    titulo, ano, categoria = livro
    return {
        "id": livro_id,
        "titulo": titulo,
        "ano": ano,
        "categoria": categoria,
        "regras": "dnd5e-2014",
    }


@router.get("/livros")
def listar_livros():
    return {
        "data": [dados_livro(livro_id, livro) for livro_id, livro in LIVROS.items()]
    }


@router.get("/livros/{livro_id}")
def buscar_livro(livro_id: str):
    livro = LIVROS.get(livro_id)
    if livro is None:
        raise HTTPException(404, "Livro não encontrado.")

    return {
        "data": {
            **dados_livro(livro_id, livro),
            "opcoes_referenciadas": [
                opcao for opcao in OPCOES_REFERENCIADAS
                if livro_id in opcao["fontes"]
            ],
        }
    }

@router.get("/arquetipos/{class_name}")
async def get_arquetipos(class_name: str):
    dados = ARQUETIPOS_POR_CLASSE.get(
        class_name, {"nivel": 3, "arquetipos": []}
    )
    return {**dados, "niveis_asi": niveis_asi(class_name)}

@router.get("/regras/progressao-2014")
def progressao_2014():
    return {"data": [
        {
            "id": chave,
            "nome": nome,
            "niveis_asi": niveis,
            "nivel_arquetipo": ARQUETIPOS_POR_CLASSE.get(nome, {}).get("nivel"),
            "arquetipos": ARQUETIPOS_POR_CLASSE.get(nome, {}).get("arquetipos", []),
        }
        for chave, (nome, niveis) in CLASSES_PROGRESSION.items()
    ]}


@router.get(
    "/characters/{character_id}/niveis",
    dependencies=[Depends(dono_ou_mestre)],
)
def retratos_de_nivel(character_id: UUID):
    cid = str(character_id)
    consulta = (
        supabase.table("characters").select("id")
        .eq("id", cid).eq("campaign_id", campanha_atual()).limit(1)
    )
    if not ler_supabase(consulta).data:
        raise HTTPException(404, "Personagem não encontrado nesta campanha.")

    consulta = (
        supabase.table("ficha_niveis").select("nivel,retrato")
        .eq("character_id", cid).order("nivel")
    )
    return {"data": ler_supabase(consulta).data or []}