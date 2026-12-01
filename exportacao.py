"""Exportação de relatórios e backup do banco de estoque."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from db_estoque import listar_movimentacoes, listar_produtos


def exportar_estoque_csv(
    arquivo_csv: str | Path,
    caminho: str | Path,
) -> int:
    """Exporta posição atual do estoque para CSV separado por ponto e vírgula."""
    produtos = listar_produtos(caminho=caminho)
    destino = Path(arquivo_csv)
    destino.parent.mkdir(parents=True, exist_ok=True)
    campos = [
        "codigo",
        "nome",
        "categoria",
        "preco",
        "quantidade",
        "estoque_minimo",
        "valor_em_estoque",
    ]
    with destino.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        for produto in produtos:
            escritor.writerow(
                {
                    **produto,
                    "valor_em_estoque": round(
                        float(produto["preco"]) * int(produto["quantidade"]), 2
                    ),
                }
            )
    return len(produtos)


def exportar_movimentacoes_csv(
    arquivo_csv: str | Path,
    caminho: str | Path,
) -> int:
    """Exporta o histórico de movimentações para CSV."""
    movimentacoes = listar_movimentacoes(1000, caminho)
    destino = Path(arquivo_csv)
    destino.parent.mkdir(parents=True, exist_ok=True)
    campos = ["id", "produto_codigo", "produto_nome", "tipo", "quantidade", "data"]
    with destino.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        escritor.writerows(movimentacoes)
    return len(movimentacoes)


def criar_backup(destino: str | Path, caminho: str | Path) -> Path:
    """Cria cópia consistente do banco usando a API de backup do SQLite."""
    origem = Path(caminho)
    arquivo_backup = Path(destino)
    arquivo_backup.parent.mkdir(parents=True, exist_ok=True)
    banco_origem = sqlite3.connect(origem)
    banco_destino = sqlite3.connect(arquivo_backup)
    try:
        banco_origem.backup(banco_destino)
    finally:
        banco_destino.close()
        banco_origem.close()
    return arquivo_backup
