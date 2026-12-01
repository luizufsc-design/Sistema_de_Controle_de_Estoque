import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db_estoque import (  # noqa: E402
    atualizar_produto,
    cadastrar_produto,
    criar_tabelas,
    excluir_produto,
    listar_movimentacoes,
    listar_produtos,
    obter_resumo,
    registrar_movimentacao,
)
from exportacao import (  # noqa: E402
    criar_backup,
    exportar_estoque_csv,
    exportar_movimentacoes_csv,
)


class TesteControleEstoque(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self.pasta.name)
        self.banco = self.raiz / "dados" / "teste.sqlite3"
        criar_tabelas(self.banco)

    def tearDown(self):
        self.pasta.cleanup()

    def produto(self, codigo="P001", nome="Caneta", categoria="Papelaria", preco="2.50"):
        return {
            "codigo": codigo,
            "nome": nome,
            "categoria": categoria,
            "preco": preco,
            "estoque_minimo": "2",
        }

    def test_cadastra_produto_e_impede_codigo_duplicado(self):
        cadastrar_produto(self.produto(), self.banco)
        with self.assertRaises(sqlite3.IntegrityError):
            cadastrar_produto(self.produto(nome="Outra caneta"), self.banco)
        self.assertEqual(len(listar_produtos(caminho=self.banco)), 1)

    def test_edita_produto_sem_alterar_codigo(self):
        cadastrar_produto(self.produto(), self.banco)
        self.assertTrue(
            atualizar_produto(
                "P001",
                self.produto(nome="Caneta azul", preco="3,00"),
                self.banco,
            )
        )
        produto = listar_produtos(caminho=self.banco)[0]
        self.assertEqual(produto["codigo"], "P001")
        self.assertEqual(produto["nome"], "Caneta azul")
        self.assertEqual(produto["preco"], 3.0)

    def test_entrada_saida_e_historico(self):
        cadastrar_produto(self.produto(), self.banco)
        registrar_movimentacao("P001", "entrada", 10, self.banco)
        registrar_movimentacao("P001", "saida", 3, self.banco)
        self.assertEqual(listar_produtos(caminho=self.banco)[0]["quantidade"], 7)
        self.assertEqual(len(listar_movimentacoes(caminho=self.banco)), 2)

    def test_nao_permite_saida_maior_que_o_saldo(self):
        cadastrar_produto(self.produto(), self.banco)
        registrar_movimentacao("P001", "entrada", 2, self.banco)
        with self.assertRaises(ValueError):
            registrar_movimentacao("P001", "saida", 3, self.banco)
        self.assertEqual(listar_produtos(caminho=self.banco)[0]["quantidade"], 2)

    def test_quantidade_de_movimentacao_deve_ser_positiva(self):
        cadastrar_produto(self.produto(), self.banco)
        with self.assertRaises(ValueError):
            registrar_movimentacao("P001", "entrada", 0, self.banco)
        with self.assertRaises(ValueError):
            registrar_movimentacao("P001", "entrada", -1, self.banco)

    def test_categoria_e_resumo_financeiro(self):
        cadastrar_produto(self.produto(), self.banco)
        cadastrar_produto(self.produto("P002", "Lapis", "Papelaria", "1.25"), self.banco)
        cadastrar_produto(self.produto("P003", "Copo", "Cozinha", "5.00"), self.banco)
        registrar_movimentacao("P001", "entrada", 4, self.banco)
        registrar_movimentacao("P002", "entrada", 2, self.banco)
        papelaria = listar_produtos("papelaria", self.banco)
        self.assertEqual(len(papelaria), 2)
        resumo = obter_resumo(self.banco)
        self.assertEqual(resumo["total_produtos"], 3)
        self.assertEqual(resumo["total_unidades"], 6)
        self.assertEqual(resumo["valor_total"], 12.5)

    def test_nao_exclui_produto_com_historico(self):
        cadastrar_produto(self.produto(), self.banco)
        registrar_movimentacao("P001", "entrada", 1, self.banco)
        with self.assertRaises(sqlite3.IntegrityError):
            excluir_produto("P001", self.banco)

    def test_exporta_relatorios_e_backup(self):
        cadastrar_produto(self.produto(), self.banco)
        registrar_movimentacao("P001", "entrada", 5, self.banco)
        estoque_csv = self.raiz / "relatorios" / "estoque.csv"
        movimentos_csv = self.raiz / "relatorios" / "movimentos.csv"
        backup = self.raiz / "backups" / "copia.sqlite3"
        self.assertEqual(exportar_estoque_csv(estoque_csv, self.banco), 1)
        self.assertEqual(exportar_movimentacoes_csv(movimentos_csv, self.banco), 1)
        self.assertTrue(criar_backup(backup, self.banco).exists())
        self.assertIn("Caneta", estoque_csv.read_text(encoding="utf-8-sig"))
        self.assertIn("entrada", movimentos_csv.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
