"""Interface gráfica para o Sistema de Controle de Estoque (Tarefa 05)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

try:
    import PySimpleGUI as sg
except ImportError:
    try:
        import FreeSimpleGUI as sg
    except ImportError as erro:
        raise SystemExit(
            "Instale a dependência com: python -m pip install -r requirements.txt"
        ) from erro

from db_estoque import (
    atualizar_produto,
    cadastrar_produto,
    criar_tabelas,
    excluir_produto,
    listar_categorias,
    listar_movimentacoes,
    listar_produtos,
    obter_resumo,
    registrar_movimentacao,
)
from exportacao import criar_backup, exportar_estoque_csv, exportar_movimentacoes_csv


BANCO = Path(__file__).resolve().with_name("estoque.sqlite3")
COLUNAS_PRODUTOS = [
    "Código",
    "Produto",
    "Categoria",
    "Preço",
    "Quantidade",
    "Mínimo",
]
COLUNAS_ESTOQUE = [
    "Código",
    "Produto",
    "Categoria",
    "Quantidade",
    "Mínimo",
    "Situação",
    "Valor",
]
COLUNAS_MOVIMENTOS = [
    "ID",
    "Código",
    "Produto",
    "Tipo",
    "Quantidade",
    "Data",
]


def moeda(valor: float) -> str:
    """Formata valores no padrão brasileiro."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def criar_layout() -> list:
    """Cria o menu principal e as abas de navegação do sistema."""
    menu = [
        [
            "Arquivo",
            [
                "Exportar estoque CSV",
                "Exportar movimentações CSV",
                "Fazer backup",
                "Sair",
            ],
        ],
        ["Ajuda", ["Sobre"]],
    ]

    aba_painel = [
        [
            sg.Text(
                "PAINEL DO ESTOQUE",
                font=("Arial", 18, "bold"),
                text_color="#17324d",
            )
        ],
        [
            sg.Text("Produtos: 0", key="-KPI-PRODUTOS-", size=(22, 2), font=("Arial", 13, "bold")),
            sg.Text("Unidades: 0", key="-KPI-UNIDADES-", size=(22, 2), font=("Arial", 13, "bold")),
            sg.Text("Valor em estoque: R$ 0,00", key="-KPI-VALOR-", size=(28, 2), font=("Arial", 13, "bold")),
            sg.Text("Estoque baixo: 0", key="-KPI-BAIXO-", size=(22, 2), font=("Arial", 13, "bold"), text_color="#a23b3b"),
        ],
        [
            sg.Text(
                "Quantidade dos produtos com maior saldo",
                font=("Arial", 11, "bold"),
                text_color="#52616b",
            )
        ],
        [
            sg.Graph(
                canvas_size=(760, 300),
                graph_bottom_left=(0, 0),
                graph_top_right=(760, 300),
                background_color="#fffdf8",
                key="-GRAFICO-",
                expand_x=True,
            )
        ],
        [
            sg.Text(
                "Os indicadores são atualizados após cada cadastro ou movimentação.",
                text_color="#52616b",
            )
        ],
    ]

    aba_produtos = [
        [
            sg.Frame(
                "Cadastro de produto",
                [
                    [
                        sg.Text("Código *", size=(10, 1)),
                        sg.Input(key="-CODIGO-", size=(18, 1)),
                        sg.Text("Nome *", size=(9, 1)),
                        sg.Input(key="-NOME-", size=(30, 1)),
                        sg.Text("Categoria *", size=(11, 1)),
                        sg.Input(key="-CATEGORIA-", size=(22, 1)),
                    ],
                    [
                        sg.Text("Preço *", size=(10, 1)),
                        sg.Input(key="-PRECO-", size=(18, 1)),
                        sg.Text("Estoque mínimo", size=(13, 1)),
                        sg.Input("5", key="-MINIMO-", size=(10, 1)),
                        sg.Text(
                            "O saldo inicial começa em zero; registre uma entrada.",
                            text_color="#52616b",
                        ),
                    ],
                ],
                expand_x=True,
            )
        ],
        [
            sg.Button("Cadastrar produto", key="-CADASTRAR-PRODUTO-"),
            sg.Button("Salvar edição", key="-EDITAR-PRODUTO-"),
            sg.Button("Excluir produto", key="-EXCLUIR-PRODUTO-"),
            sg.Button("Limpar formulário", key="-LIMPAR-PRODUTO-"),
        ],
        [
            sg.Table(
                values=[],
                headings=COLUNAS_PRODUTOS,
                key="-TABELA-PRODUTOS-",
                auto_size_columns=False,
                col_widths=[14, 28, 20, 13, 13, 12],
                justification="left",
                num_rows=14,
                enable_events=True,
                select_mode=sg.TABLE_SELECT_MODE_BROWSE,
                alternating_row_color="#edf3f7",
                expand_x=True,
                expand_y=True,
            )
        ],
    ]

    aba_movimentacoes = [
        [
            sg.Frame(
                "Registrar entrada ou saída",
                [
                    [
                        sg.Text("Produto", size=(10, 1)),
                        sg.Combo(
                            values=[],
                            key="-PRODUTO-MOV-",
                            size=(26, 1),
                            readonly=True,
                        ),
                        sg.Radio(
                            "Entrada",
                            group_id="-TIPO-MOV-",
                            key="-TIPO-ENTRADA-",
                            default=True,
                        ),
                        sg.Radio(
                            "Saída",
                            group_id="-TIPO-MOV-",
                            key="-TIPO-SAIDA-",
                        ),
                        sg.Text("Quantidade", size=(10, 1)),
                        sg.Input(key="-QTD-MOV-", size=(10, 1)),
                        sg.Button("Registrar", key="-REGISTRAR-MOV-"),
                    ]
                ],
                expand_x=True,
            )
        ],
        [
            sg.Text(
                "Histórico recente",
                font=("Arial", 12, "bold"),
                text_color="#17324d",
            )
        ],
        [
            sg.Table(
                values=[],
                headings=COLUNAS_MOVIMENTOS,
                key="-TABELA-MOV-",
                auto_size_columns=False,
                col_widths=[8, 16, 28, 14, 14, 24],
                justification="left",
                num_rows=16,
                alternating_row_color="#edf3f7",
                expand_x=True,
                expand_y=True,
            )
        ],
    ]

    aba_estoque = [
        [
            sg.Text("Filtrar categoria:"),
            sg.Input(key="-FILTRO-CATEGORIA-", size=(28, 1)),
            sg.Button("Filtrar", key="-FILTRAR-ESTOQUE-"),
            sg.Button("Limpar filtro", key="-LIMPAR-FILTRO-"),
        ],
        [
            sg.Table(
                values=[],
                headings=COLUNAS_ESTOQUE,
                key="-TABELA-ESTOQUE-",
                auto_size_columns=False,
                col_widths=[14, 28, 20, 13, 12, 14, 16],
                justification="left",
                num_rows=16,
                alternating_row_color="#edf3f7",
                expand_x=True,
                expand_y=True,
            )
        ],
        [
            sg.Text(
                "A situação fica BAIXO quando a quantidade é menor ou igual ao mínimo configurado.",
                text_color="#a23b3b",
            )
        ],
    ]

    aba_relatorios = [
        [
            sg.Text(
                "Relatórios e manutenção",
                font=("Arial", 16, "bold"),
                text_color="#17324d",
            )
        ],
        [
            sg.Button("Exportar estoque CSV", key="-EXPORTAR-ESTOQUE-"),
            sg.Button("Exportar movimentações CSV", key="-EXPORTAR-MOV-"),
            sg.Button("Fazer backup SQLite", key="-BACKUP-"),
        ],
        [
            sg.Text(
                "O backup é uma cópia consistente do banco; os arquivos gerados ficam na pasta backups/.",
                text_color="#52616b",
            )
        ],
        [
            sg.Table(
                values=[],
                headings=COLUNAS_MOVIMENTOS,
                key="-TABELA-RELATORIO-",
                auto_size_columns=False,
                col_widths=[8, 16, 28, 14, 14, 24],
                justification="left",
                num_rows=16,
                alternating_row_color="#edf3f7",
                expand_x=True,
                expand_y=True,
            )
        ],
    ]

    abas = [
        [
            sg.Tab("Painel", aba_painel, key="-ABA-PAINEL-"),
            sg.Tab("Produtos", aba_produtos, key="-ABA-PRODUTOS-"),
            sg.Tab("Movimentações", aba_movimentacoes, key="-ABA-MOV-"),
            sg.Tab("Estoque atual", aba_estoque, key="-ABA-ESTOQUE-"),
            sg.Tab("Relatórios", aba_relatorios, key="-ABA-RELATORIOS-"),
        ]
    ]
    return [
        [sg.Menu(menu)],
        [
            sg.Text(
                "SISTEMA DE CONTROLE DE ESTOQUE",
                font=("Arial", 21, "bold"),
                text_color="#17324d",
                justification="center",
                expand_x=True,
            )
        ],
        [
            sg.Text(
                "Tarefa 05 • SQLite • INE5201",
                font=("Arial", 10),
                text_color="#52616b",
                justification="center",
                expand_x=True,
            )
        ],
        [sg.TabGroup(abas, expand_x=True, expand_y=True)],
        [
            sg.Text(
                "Pronto.",
                key="-STATUS-",
                size=(110, 1),
                text_color="#315b7d",
            )
        ],
    ]


def main() -> None:
    """Inicializa o banco e processa os eventos do menu e das abas."""
    try:
        criar_tabelas(BANCO)
    except (OSError, sqlite3.Error) as erro:
        sg.popup_error(f"Não foi possível preparar o banco:\n{erro}")
        return

    janela = sg.Window(
        "Controle de Estoque — Tarefa 05",
        criar_layout(),
        finalize=True,
        resizable=True,
        size=(1220, 820),
        margins=(16, 14),
    )
    codigo_selecionado: str | None = None
    produtos_visiveis: list[dict[str, object]] = []
    filtro_atual: str | None = None

    def status(texto: str, erro: bool = False) -> None:
        janela["-STATUS-"].update(
            texto,
            text_color="#a23b3b" if erro else "#315b7d",
        )

    def desenhar_grafico(produtos: list[dict[str, object]]) -> None:
        grafico = janela["-GRAFICO-"]
        grafico.erase()
        grafico.draw_line((50, 35), (50, 255), color="#52616b", width=2)
        grafico.draw_line((50, 35), (735, 35), color="#52616b", width=2)
        top = sorted(
            produtos,
            key=lambda produto: int(produto["quantidade"]),
            reverse=True,
        )[:8]
        if not top:
            grafico.draw_text(
                "Cadastre produtos e registre entradas para visualizar o gráfico.",
                (390, 150),
                color="#52616b",
            )
            return

        maximo = max(1, max(int(produto["quantidade"]) for produto in top))
        largura = 50
        espacamento = 32
        for indice, produto in enumerate(top):
            x1 = 75 + indice * (largura + espacamento)
            x2 = x1 + largura
            quantidade = int(produto["quantidade"])
            altura = max(3, int(quantidade / maximo * 175))
            grafico.draw_rectangle(
                (x1, 37),
                (x2, 37 + altura),
                line_color="#315b7d",
                fill_color="#67a7c7",
                line_width=1,
            )
            grafico.draw_text(
                str(quantidade),
                (x1 + largura // 2, 43 + altura),
                color="#17324d",
            )
            grafico.draw_text(
                str(produto["codigo"])[:8],
                (x1 + largura // 2, 18),
                color="#52616b",
            )

    def atualizar_tudo(filtro: str | None = None) -> None:
        nonlocal produtos_visiveis, filtro_atual
        filtro_atual = filtro.strip() if filtro and filtro.strip() else None
        todos = listar_produtos(caminho=BANCO)
        produtos_visiveis = listar_produtos(filtro_atual, BANCO)
        linhas_produtos = [
            [
                produto["codigo"],
                produto["nome"],
                produto["categoria"],
                moeda(float(produto["preco"])),
                produto["quantidade"],
                produto["estoque_minimo"],
            ]
            for produto in produtos_visiveis
        ]
        janela["-TABELA-PRODUTOS-"].update(values=linhas_produtos)

        linhas_estoque = [
            [
                produto["codigo"],
                produto["nome"],
                produto["categoria"],
                produto["quantidade"],
                produto["estoque_minimo"],
                "BAIXO" if int(produto["quantidade"]) <= int(produto["estoque_minimo"]) else "OK",
                moeda(float(produto["preco"]) * int(produto["quantidade"])),
            ]
            for produto in produtos_visiveis
        ]
        janela["-TABELA-ESTOQUE-"].update(values=linhas_estoque)
        janela["-PRODUTO-MOV-"].update(
            values=[str(produto["codigo"]) for produto in todos]
        )

        movimentos = listar_movimentacoes(200, BANCO)
        linhas_movimentos = [
            [
                movimento["id"],
                movimento["produto_codigo"],
                movimento["produto_nome"],
                "Entrada" if movimento["tipo"] == "entrada" else "Saída",
                movimento["quantidade"],
                movimento["data"],
            ]
            for movimento in movimentos
        ]
        janela["-TABELA-MOV-"].update(values=linhas_movimentos)
        janela["-TABELA-RELATORIO-"].update(values=linhas_movimentos)

        resumo = obter_resumo(BANCO)
        janela["-KPI-PRODUTOS-"].update(
            f"Produtos: {resumo['total_produtos']}"
        )
        janela["-KPI-UNIDADES-"].update(
            f"Unidades: {resumo['total_unidades']}"
        )
        janela["-KPI-VALOR-"].update(
            f"Valor em estoque: {moeda(float(resumo['valor_total']))}"
        )
        janela["-KPI-BAIXO-"].update(
            f"Estoque baixo: {resumo['produtos_baixos']}"
        )
        desenhar_grafico(todos)

    def limpar_formulario() -> None:
        nonlocal codigo_selecionado
        codigo_selecionado = None
        janela["-CODIGO-"].update("", disabled=False)
        janela["-NOME-"].update("")
        janela["-CATEGORIA-"].update("")
        janela["-PRECO-"].update("")
        janela["-MINIMO-"].update("5")
        janela["-TABELA-PRODUTOS-"].update(select_rows=[])

    def dados_produto(valores: dict) -> dict[str, object]:
        return {
            "codigo": valores.get("-CODIGO-", ""),
            "nome": valores.get("-NOME-", ""),
            "categoria": valores.get("-CATEGORIA-", ""),
            "preco": valores.get("-PRECO-", ""),
            "estoque_minimo": valores.get("-MINIMO-", "5"),
        }

    def exportar_estoque() -> None:
        destino = Path(__file__).resolve().parent / "relatorios" / "estoque_atual.csv"
        quantidade = exportar_estoque_csv(destino, BANCO)
        status(f"{quantidade} produto(s) exportado(s) para {destino}.")
        sg.popup_ok(f"Relatório salvo em:\n{destino}")

    def exportar_movimentos() -> None:
        destino = (
            Path(__file__).resolve().parent
            / "relatorios"
            / "historico_movimentacoes.csv"
        )
        quantidade = exportar_movimentacoes_csv(destino, BANCO)
        status(f"{quantidade} movimentação(ões) exportada(s).")
        sg.popup_ok(f"Relatório salvo em:\n{destino}")

    def fazer_backup() -> None:
        agora = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = (
            Path(__file__).resolve().parent
            / "backups"
            / f"estoque_backup_{agora}.sqlite3"
        )
        criar_backup(destino, BANCO)
        status(f"Backup criado: {destino.name}")
        sg.popup_ok(f"Backup criado em:\n{destino}")

    try:
        atualizar_tudo()
    except sqlite3.Error as erro:
        status(f"Erro ao carregar dados: {erro}", erro=True)

    while True:
        evento, valores = janela.read()
        if evento in (sg.WIN_CLOSED, "Sair", "-SAIR-"):
            break

        if evento in ("-CADASTRAR-PRODUTO-",):
            try:
                cadastrar_produto(dados_produto(valores), BANCO)
                limpar_formulario()
                atualizar_tudo(filtro_atual)
                status("Produto cadastrado; registre uma entrada para atualizar o saldo.")
            except ValueError as erro:
                sg.popup_error(str(erro))
            except sqlite3.IntegrityError:
                sg.popup_error("Esse código já está cadastrado.")
            except sqlite3.Error as erro:
                sg.popup_error(f"Erro ao cadastrar produto:\n{erro}")

        elif evento == "-EDITAR-PRODUTO-":
            if codigo_selecionado is None:
                sg.popup_error("Selecione um produto na tabela antes de editar.")
                continue
            try:
                if atualizar_produto(
                    codigo_selecionado,
                    dados_produto(valores),
                    BANCO,
                ):
                    limpar_formulario()
                    atualizar_tudo(filtro_atual)
                    status("Dados do produto atualizados.")
                else:
                    sg.popup_error("O produto selecionado não foi encontrado.")
            except ValueError as erro:
                sg.popup_error(str(erro))
            except sqlite3.Error as erro:
                sg.popup_error(f"Erro ao editar produto:\n{erro}")

        elif evento == "-EXCLUIR-PRODUTO-":
            if codigo_selecionado is None:
                sg.popup_error("Selecione um produto na tabela antes de excluir.")
                continue
            resposta = sg.popup_yes_no(
                f"Confirma excluir o produto {codigo_selecionado}?"
            )
            if resposta == "Yes":
                try:
                    if excluir_produto(codigo_selecionado, BANCO):
                        limpar_formulario()
                        atualizar_tudo(filtro_atual)
                        status("Produto excluído.")
                    else:
                        sg.popup_error("Produto não encontrado.")
                except sqlite3.IntegrityError:
                    sg.popup_error(
                        "Não é possível excluir um produto com movimentações. "
                        "O histórico é preservado."
                    )
                except sqlite3.Error as erro:
                    sg.popup_error(f"Erro ao excluir produto:\n{erro}")

        elif evento == "-LIMPAR-PRODUTO-":
            limpar_formulario()
            status("Formulário limpo.")

        elif evento == "-TABELA-PRODUTOS-":
            selecionadas = valores.get("-TABELA-PRODUTOS-", [])
            if selecionadas:
                indice = selecionadas[0]
                if 0 <= indice < len(produtos_visiveis):
                    produto = produtos_visiveis[indice]
                    codigo_selecionado = str(produto["codigo"])
                    janela["-CODIGO-"].update(
                        codigo_selecionado,
                        disabled=True,
                    )
                    janela["-NOME-"].update(produto["nome"])
                    janela["-CATEGORIA-"].update(produto["categoria"])
                    janela["-PRECO-"].update(str(produto["preco"]))
                    janela["-MINIMO-"].update(str(produto["estoque_minimo"]))
                    status(
                        "Código não é alterado para preservar o histórico de movimentações."
                    )

        elif evento == "-REGISTRAR-MOV-":
            tipo = "entrada" if valores.get("-TIPO-ENTRADA-") else "saida"
            try:
                registrar_movimentacao(
                    valores.get("-PRODUTO-MOV-", "") or "",
                    tipo,
                    valores.get("-QTD-MOV-", ""),
                    BANCO,
                )
                janela["-QTD-MOV-"].update("")
                atualizar_tudo(filtro_atual)
                status("Movimentação registrada e saldo atualizado.")
            except ValueError as erro:
                sg.popup_error(str(erro))
            except sqlite3.Error as erro:
                sg.popup_error(f"Erro ao registrar movimentação:\n{erro}")

        elif evento == "-FILTRAR-ESTOQUE-":
            filtro = valores.get("-FILTRO-CATEGORIA-", "")
            atualizar_tudo(filtro)
            status(
                f"Filtro aplicado: {filtro.strip() or 'todas as categorias'}."
            )

        elif evento == "-LIMPAR-FILTRO-":
            janela["-FILTRO-CATEGORIA-"].update("")
            atualizar_tudo()
            status("Exibindo todas as categorias.")

        elif evento in ("-EXPORTAR-ESTOQUE-", "Exportar estoque CSV"):
            try:
                exportar_estoque()
            except (OSError, sqlite3.Error) as erro:
                sg.popup_error(f"Falha ao exportar estoque:\n{erro}")

        elif evento in ("-EXPORTAR-MOV-", "Exportar movimentações CSV"):
            try:
                exportar_movimentos()
            except (OSError, sqlite3.Error) as erro:
                sg.popup_error(f"Falha ao exportar histórico:\n{erro}")

        elif evento in ("-BACKUP-", "Fazer backup"):
            try:
                fazer_backup()
            except (OSError, sqlite3.Error) as erro:
                sg.popup_error(f"Falha ao criar backup:\n{erro}")

        elif evento == "Sobre":
            sg.popup(
                "Sistema de Controle de Estoque — Tarefa 05\n"
                "Python, SQLite e interface compatível com PySimpleGUI."
            )

    janela.close()


if __name__ == "__main__":
    main()
