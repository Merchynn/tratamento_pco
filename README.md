# Contingency Data Treatment and SQL Server Load

Pipeline em Python para tratar um arquivo de contingência, decompor endereços em campos estruturados, verificar duplicidades e carregar os dados em uma tabela do SQL Server.

## Objetivo

A fonte contém registros de decisão e um endereço concatenado com separadores. O script transforma esse material em uma estrutura adequada para carga relacional e consolidação posterior.

## Etapas

1. lê o arquivo CSV de entrada como texto;
2. separa endereço em logradouro, número, complemento, bairro, cidade e CEP;
3. remove ruídos do logradouro;
4. padroniza os nomes das colunas;
5. remove acentos dos cabeçalhos;
6. exporta uma versão tratada delimitada por ponto e vírgula;
7. verifica linhas duplicadas;
8. lê credenciais a partir de variáveis de ambiente;
9. abre uma transação no SQL Server;
10. limpa e recarrega a tabela de entrada;
11. prepara a consolidação dos registros.

## Arquivo principal

- `tratamento.py`: transformação do arquivo e carga no banco.

## Tecnologias

- Python 3;
- pandas e NumPy;
- expressões regulares;
- python-dotenv;
- SQLAlchemy;
- pymssql;
- SQL Server.

## Instalação

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` local, nunca versionado:

```env
DB_SERVER=servidor
DB_DATABASE=banco
DB_USERNAME=usuario
DB_PASSWORD=senha
```

## Execução

O nome do arquivo de entrada e o arquivo de saída ainda estão definidos diretamente em `tratamento.py`. Depois de ajustá-los:

```bash
python tratamento.py
```

## Decisões técnicas

- leitura de todas as colunas como texto para preservar identificadores;
- decomposição determinística do endereço pelo separador `|`;
- reconhecimento de CEP com expressão regular;
- normalização Unicode dos cabeçalhos;
- carga em chunks de mil registros;
- transação explícita com rollback em caso de falha;
- credenciais externas ao código.

## Riscos operacionais

A rotina executa `TRUNCATE TABLE` antes da carga. Portanto:

- confirme o ambiente e a tabela de destino;
- faça backup ou utilize staging quando necessário;
- valide o DataFrame antes de abrir a transação;
- evite executar duas instâncias simultaneamente.

## Limitações atuais

- nomes de arquivos e tabela estão fixados no código;
- a função de endereço aparece duas vezes, sendo a segunda a versão efetiva;
- existem imports duplicados e não utilizados;
- a heurística depende da ordem das partes do endereço;
- não há validação formal de schema;
- o SQL de consolidação permanece incorporado ao script;
- não há testes automatizados.

## Evolução recomendada

- criar uma CLI para entrada, saída e tabela de destino;
- manter apenas uma implementação do parser de endereço;
- dividir transformação e carga em módulos;
- adicionar modo de validação sem escrita;
- mover o SQL para arquivos separados;
- criar testes para diferentes formatos de endereço;
- substituir `TRUNCATE + append` por estratégia de staging e troca controlada quando aplicável.

## Segurança

O `.gitignore` bloqueia `.env`, arquivos de entrada, exports e logs. Use uma conta técnica com o menor conjunto de permissões necessário.