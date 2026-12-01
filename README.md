# Sistema_de_Controle_de_Estoque — Tarefa 05 (INE5201)

Aplicação de controle de estoque em Python, SQLite e interface gráfica compatível
com PySimpleGUI. O sistema cadastra produtos, registra entradas e saídas, consulta
saldo, alerta estoque baixo e exporta relatórios.

## Requisitos e execução

- Python 3.10 ou superior
- PySimpleGUI ou FreeSimpleGUI

O programa tenta importar PySimpleGUI primeiro e usa FreeSimpleGUI como alternativa
compatível. Instale a dependência recomendada:

```bash
python -m pip install -r requirements.txt
```

Execute a partir da pasta do projeto:

```bash
python estoque_gui.py
```

No Thonny, instale `FreeSimpleGUI` em **Tools → Manage packages**, abra
`estoque_gui.py` e pressione **F5**. O banco `estoque.sqlite3` e as tabelas são
criados automaticamente na primeira execução.

## Funcionalidades

- Navegação por abas: Painel, Produtos, Movimentações, Estoque atual e Relatórios.
- Cadastro e edição de código, nome, categoria, preço e estoque mínimo.
- Código do produto não pode ser alterado após o cadastro para preservar o histórico.
- Entradas e saídas atualizam o saldo e são gravadas na mesma transação SQLite.
- Uma saída maior que o saldo e quantidades não positivas são rejeitadas.
- Consulta por categoria, alerta de estoque baixo e histórico de movimentações.
- Painel com indicadores e gráfico de barras das quantidades em estoque.
- Cálculo do valor total em estoque.
- Exportação CSV da posição atual e do histórico.
- Backup consistente do SQLite pela API de backup do próprio SQLite.
- Produto com movimentações não pode ser excluído; o histórico é preservado.

## Modelo do banco

```mermaid
erDiagram
    PRODUTOS ||--o{ MOVIMENTACOES : possui
    PRODUTOS {
        TEXT codigo PK
        TEXT nome
        TEXT categoria
        REAL preco
        INTEGER quantidade
        INTEGER estoque_minimo
    }
    MOVIMENTACOES {
        INTEGER id PK
        TEXT produto_codigo FK
        TEXT tipo
        INTEGER quantidade
        TIMESTAMP data
    }
```

O esquema completo está em `banco.sql`. O saldo é alterado pela rotina
`registrar_movimentacao`: atualização do produto e inclusão do histórico ocorrem
na mesma transação, evitando que uma operação parcial deixe o banco inconsistente.

## Organização do código

- `estoque_gui.py`: menu, abas e eventos da interface.
- `db_estoque.py`: validações, CRUD, estoque, movimentações e indicadores.
- `exportacao.py`: relatórios CSV e backup SQLite.
- `banco.sql`: tabelas, restrições e índices.
- `tests/test_db_estoque.py`: testes das regras e da persistência.

## Relatórios, dados locais e testes

Os CSVs são gravados em `relatorios/`; cópias de segurança ficam em `backups/`.
Essas saídas e o banco local são ignorados pelo Git para não publicar dados de uso.

```bash
python -m unittest discover -s tests -v
```

## Entrega no Moodle

Anexe o link do repositório, `estoque_gui.py`, `banco.sql` e capturas de todas as
telas do sistema aberto no Thonny. O vídeo demonstrativo de 2–3 minutos é opcional.

## Registro detalhado do GitHub Copilot

Complete com as sugestões que você realmente pediu ao Copilot, o que aproveitou ou
alterou e como verificou o resultado:

- Funcionalidade em que pedi ajuda:
- Sugestão recebida:
- O que aceitei ou modifiquei:
- Como testei:
