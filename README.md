# Sistema de Controle de Estoque

Trabalho prático desenvolvido para a disciplina de Introdução à Ciência da Computação (INE5201) da Universidade Federal de Santa Catarina (UFSC). O projeto consiste na implementação de uma aplicação de gestão de inventário em Python, integrando persistência transacional em banco de dados SQLite, controle de entradas e saídas, alertas de estoque mínimo, indicadores gráficos, exportação de relatórios e uma interface gráfica interativa.

## Tecnologias Utilizadas

* **Python 3.10+** (linguagem de programação)
* **PySimpleGUI / FreeSimpleGUI** (Biblioteca para construção da interface gráfica do usuário)
* **SQLite** (Sistema de gerenciamento de banco de dados relacional embutido)
* **Git & GitHub** (Controle de versão e versionamento em blocos sequenciais)

## Como Executar

1. Certifique-se de possuir o Python 3.10 ou superior instalado em seu ambiente.
2. Instale a dependência gráfica necessária executando o gerenciador de pacotes através do arquivo `requirements.txt` (ou instale o `FreeSimpleGUI` via **Tools → Manage packages** no Thonny):

```bash
python -m pip install -r requirements.txt
```

3. Execute o script principal através do terminal (ou pressione **F5** no Thonny) a partir da pasta do projeto — o banco `estoque.sqlite3` e suas tabelas são criados automaticamente na primeira execução:

```bash
python estoque_gui.py
```

## Funcionalidades e Estrutura

* **Interface em Abas (`estoque_gui.py`):** Navegação organizada entre *Painel* (com indicadores, valor total e gráfico de barras), *Produtos*, *Movimentações*, *Estoque atual* e *Relatórios*.
* **Regras de Negócio e Banco Relacional (`db_estoque.py` e `banco.sql`):** Cadastro de itens com código imutável, bloqueio de exclusão para produtos com histórico, rejeição de saídas maiores que o saldo ou quantidades inválidas, e atualização atômica do saldo via transações SQLite (`registrar_movimentacao`).
* **Exportação, Backup e Testes (`exportacao.py` e `tests/test_db_estoque.py`):** Geração de relatórios CSV da posição atual e do histórico em `relatorios/`, cópias de segurança consistentes em `backups/` via API nativa do SQLite, e suíte de testes unitários executável com `python -m unittest discover -s tests -v`.

---

**Relato de uso do GitHub Copilot:**

O GitHub Copilot foi utilizado como assistente de inteligência artificial durante o desenvolvimento da Tarefa 05 (Sistema de Controle de Estoque) para auxiliar nas seguintes etapas:

1. Sugestão e estruturação inicial do esquema relacional (`banco.sql`) com as tabelas `PRODUTOS` e `MOVIMENTACOES`, incluindo chaves estrangeiras e restrições de integridade.
2. Apoio na implementação da lógica de transações atômicas (`db_estoque.py`) para garantir que o registro de entradas/saídas e a atualização de saldo ocorram de forma consistente.
3. Auxílio na criação das rotinas de exportação de relatórios CSV, backup nativo do SQLite (`exportacao.py`) e dos testes automatizados (`tests/test_db_estoque.py`).
4. Suporte na montagem da interface gráfica dividida em abas, tabelas dinâmicas e gráfico de barras no painel principal utilizando PySimpleGUI/FreeSimpleGUI (`estoque_gui.py`).

