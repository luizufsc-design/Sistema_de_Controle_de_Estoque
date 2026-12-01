"""Banco SQLite e regras de negócio do controle de estoque."""

from __future__ import annotations

import math
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Mapping


PASTA_PROJETO = Path(__file__).resolve().parent
BANCO_PADRAO = PASTA_PROJETO / "estoque.sqlite3"
SCRIPT_SQL = PASTA_PROJETO / "banco.sql"


@contextmanager
def _conexao(caminho: str | Path = BANCO_PADRAO) -> Iterator[sqlite3.Connection]:
    """Gerencia uma conexão, transação e fechamento do SQLite."""
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(arquivo, timeout=10)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    try:
        yield conexao
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def criar_tabelas(caminho: str | Path = BANCO_PADRAO) -> None:
    """Cria as tabelas e os índices definidos em banco.sql."""
    with _conexao(caminho) as conexao:
        conexao.executescript(SCRIPT_SQL.read_text(encoding="utf-8"))


def validar_produto(dados: Mapping[str, object]) -> dict[str, object]:
    """Valida campos do produto; quantidade entra pelo fluxo de movimentação."""
    codigo = str(dados.get("codigo", "")).strip()
    nome = str(dados.get("nome", "")).strip()
    categoria = str(dados.get("categoria", "")).strip()
    preco_texto = str(dados.get("preco", "")).strip().replace(",", ".")
    minimo_texto = str(dados.get("estoque_minimo", "5")).strip()

    if not codigo or not nome or not categoria:
        raise ValueError("Código, nome e categoria são obrigatórios.")
    try:
        preco = float(preco_texto)
    except ValueError as erro:
        raise ValueError("O preço deve ser um número válido.") from erro
    if not math.isfinite(preco) or preco < 0:
        raise ValueError("O preço não pode ser negativo.")
    try:
        estoque_minimo = int(minimo_texto)
    except ValueError as erro:
        raise ValueError("O estoque mínimo deve ser um número inteiro.") from erro
    if estoque_minimo < 0:
        raise ValueError("O estoque mínimo não pode ser negativo.")

    return {
        "codigo": codigo,
        "nome": nome,
        "categoria": categoria,
        "preco": round(preco, 2),
        "estoque_minimo": estoque_minimo,
    }


def cadastrar_produto(
    dados: Mapping[str, object],
    caminho: str | Path = BANCO_PADRAO,
) -> None:
    """Cadastra produto com quantidade inicial zero."""
    produto = validar_produto(dados)
    with _conexao(caminho) as conexao:
        conexao.execute(
            """
            INSERT INTO produtos (codigo, nome, categoria, preco, quantidade, estoque_minimo)
            VALUES (:codigo, :nome, :categoria, :preco, 0, :estoque_minimo)
            """,
            produto,
        )


def atualizar_produto(
    codigo: str,
    dados: Mapping[str, object],
    caminho: str | Path = BANCO_PADRAO,
) -> bool:
    """Atualiza descrição e preço sem alterar código ou saldo de estoque."""
    produto = validar_produto({**dados, "codigo": codigo})
    with _conexao(caminho) as conexao:
        cursor = conexao.execute(
            """
            UPDATE produtos
            SET nome = :nome, categoria = :categoria, preco = :preco,
                estoque_minimo = :estoque_minimo
            WHERE codigo = :codigo
            """,
            produto,
        )
    return cursor.rowcount > 0


def excluir_produto(codigo: str, caminho: str | Path = BANCO_PADRAO) -> bool:
    """Exclui produto; o banco bloqueia a exclusão se houver histórico."""
    with _conexao(caminho) as conexao:
        cursor = conexao.execute(
            "DELETE FROM produtos WHERE codigo = ?",
            (codigo.strip(),),
        )
    return cursor.rowcount > 0


def obter_produto(
    codigo: str,
    caminho: str | Path = BANCO_PADRAO,
) -> dict[str, object] | None:
    """Busca um produto pelo código."""
    with _conexao(caminho) as conexao:
        linha = conexao.execute(
            "SELECT * FROM produtos WHERE codigo = ?",
            (codigo.strip(),),
        ).fetchone()
    return dict(linha) if linha else None


def listar_produtos(
    categoria: str | None = None,
    caminho: str | Path = BANCO_PADRAO,
) -> list[dict[str, object]]:
    """Lista produtos, opcionalmente filtrados por categoria."""
    with _conexao(caminho) as conexao:
        if categoria and categoria.strip():
            linhas = conexao.execute(
                """
                SELECT * FROM produtos
                WHERE categoria = ? COLLATE NOCASE
                ORDER BY nome COLLATE NOCASE, codigo
                """,
                (categoria.strip(),),
            ).fetchall()
        else:
            linhas = conexao.execute(
                "SELECT * FROM produtos ORDER BY nome COLLATE NOCASE, codigo"
            ).fetchall()
    return [dict(linha) for linha in linhas]


def listar_categorias(caminho: str | Path = BANCO_PADRAO) -> list[str]:
    """Retorna as categorias distintas cadastradas."""
    with _conexao(caminho) as conexao:
        linhas = conexao.execute(
            """
            SELECT DISTINCT categoria FROM produtos
            WHERE categoria <> ''
            ORDER BY categoria COLLATE NOCASE
            """
        ).fetchall()
    return [linha["categoria"] for linha in linhas]


def registrar_movimentacao(
    codigo: str,
    tipo: str,
    quantidade: int | str,
    caminho: str | Path = BANCO_PADRAO,
) -> int:
    """Registra entrada/saída e atualiza o saldo na mesma transação."""
    codigo = codigo.strip()
    tipo = tipo.strip().lower()
    if tipo not in {"entrada", "saida"}:
        raise ValueError("O tipo deve ser entrada ou saída.")
    try:
        quantidade_int = int(quantidade)
    except (TypeError, ValueError) as erro:
        raise ValueError("A quantidade deve ser um número inteiro.") from erro
    if quantidade_int <= 0:
        raise ValueError("A quantidade da movimentação deve ser maior que zero.")

    with _conexao(caminho) as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        produto = conexao.execute(
            "SELECT quantidade FROM produtos WHERE codigo = ?",
            (codigo,),
        ).fetchone()
        if produto is None:
            raise ValueError("Produto não encontrado.")

        saldo_atual = int(produto["quantidade"])
        if tipo == "saida" and quantidade_int > saldo_atual:
            raise ValueError(
                f"Estoque insuficiente: saldo atual de {saldo_atual} unidade(s)."
            )

        novo_saldo = (
            saldo_atual + quantidade_int
            if tipo == "entrada"
            else saldo_atual - quantidade_int
        )
        conexao.execute(
            "UPDATE produtos SET quantidade = ? WHERE codigo = ?",
            (novo_saldo, codigo),
        )
        cursor = conexao.execute(
            """
            INSERT INTO movimentacoes (produto_codigo, tipo, quantidade)
            VALUES (?, ?, ?)
            """,
            (codigo, tipo, quantidade_int),
        )
    return int(cursor.lastrowid)


def listar_movimentacoes(
    limite: int = 200,
    caminho: str | Path = BANCO_PADRAO,
) -> list[dict[str, object]]:
    """Lista o histórico mais recente com o nome do produto."""
    limite = max(1, min(int(limite), 1000))
    with _conexao(caminho) as conexao:
        linhas = conexao.execute(
            """
            SELECT m.id, m.produto_codigo, p.nome AS produto_nome, m.tipo,
                   m.quantidade, m.data
            FROM movimentacoes AS m
            JOIN produtos AS p ON p.codigo = m.produto_codigo
            ORDER BY m.id DESC
            LIMIT ?
            """,
            (limite,),
        ).fetchall()
    return [dict(linha) for linha in linhas]


def obter_resumo(caminho: str | Path = BANCO_PADRAO) -> dict[str, int | float]:
    """Calcula indicadores do painel e o valor financeiro em estoque."""
    with _conexao(caminho) as conexao:
        linha = conexao.execute(
            """
            SELECT
                COUNT(*) AS total_produtos,
                COALESCE(SUM(quantidade), 0) AS total_unidades,
                COALESCE(SUM(preco * quantidade), 0) AS valor_total,
                COALESCE(SUM(
                    CASE WHEN quantidade <= estoque_minimo THEN 1 ELSE 0 END
                ), 0) AS produtos_baixos
            FROM produtos
            """
        ).fetchone()
    resumo = dict(linha)
    resumo["valor_total"] = round(float(resumo["valor_total"]), 2)
    return resumo


