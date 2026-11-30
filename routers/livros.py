from fastapi import APIRouter, Depends, HTTPException

from auth import usuario_atual
from regras.dnd5e_2014 import ARQUETIPOS_POR_CLASSE
from regras.livros import LIVROS, OPCOES_REFERENCIADAS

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
    return ARQUETIPOS_POR_CLASSE.get(
        class_name, {"nivel": 3, "arquetipos": []}
    )