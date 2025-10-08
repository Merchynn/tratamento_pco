import pandas as pd
import os
import chardet
import csv
import re
import pymssql
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import unicodedata 
import numpy as np
pd.set_option('display.max_colwidth', None)

# caminho = r'C:\Users\NI422434\OneDrive - V.tal\Área de Trabalho\Códigos\BASE CONTIGENCIA ENTRADA'
# arquivo = 'TB_CRDT_BASE_CONTINGENCIA_ENTRADA.txt'
# full_path = os.path.join(caminho,arquivo)
# full_path

df_bruto = pd.read_csv('Token,_Requeststatus_1759925452528.csv',sep=',',dtype=str)

def analisar_endereco(endereco_str):
    # Dicionário para guardar os resultados. por padrão vai ser nulo
    resultado = {
        'LOGRADOURO': None, 'NUMERO': None, 'COMPLEMENTO': None,
        'BAIRRO': None, 'CIDADE': None, 'CEP': None
    }

    # Se o endereço for nulo ou não for uma string, retorna os valores nulos
    if pd.isna(endereco_str) or not isinstance(endereco_str, str):
        return pd.Series(resultado)

    # Divide o endereço pelo separador '|' e remove espaços extras
    partes = [p.strip() for p in endereco_str.split('|')]
    partes = [p for p in partes if p] # Remove partes que ficaram vazias

  

    # 1. Tenta identificar o CEP (geralmente 8 dígitos no final)
    if partes and re.match(r'^\d{8}$', partes[-1]):
        resultado['CEP'] = partes.pop(-1)

    # 2. O que sobrou, a última parte é provavelmente a CIDADE
    if partes:
        resultado['CIDADE'] = partes.pop(-1)

    # 3. A penúltima parte é provavelmente o BAIRRO
    if partes:
        resultado['BAIRRO'] = partes.pop(-1)
        
    # --- Lógica para o que sobrou (Logradouro, Número, Complemento) ---

    if partes:
       
        resultado['LOGRADOURO'] = partes.pop(0)
        
        
        numero_encontrado = False
        remanescentes = []
        for parte in partes:
            if parte.isdigit() and not numero_encontrado:
                resultado['NUMERO'] = parte
                numero_encontrado = True
            else:
                remanescentes.append(parte)
        
     
        if remanescentes:
            resultado['COMPLEMENTO'] = ', '.join(remanescentes)

    return pd.Series(resultado)

# 3. Aplicando a função na coluna 'Endereço'
df_enderecos_tratados = df_bruto['Endereço'].apply(analisar_endereco)

# 4. Juntando as novas colunas ao DataFrame original
df_final = pd.concat([df_bruto, df_enderecos_tratados], axis=1)

# 5. Opcional: remover a coluna de endereço original
df_final = df_final.drop('Endereço', axis=1)
def analisar_endereco(endereco_str):
    resultado = {
        'LOGRADOURO': None, 'NUMERO': None, 'COMPLEMENTO': None,
        'BAIRRO': None, 'CIDADE': None, 'CEP': None
    }

    if pd.isna(endereco_str) or not isinstance(endereco_str, str):
        return pd.Series(resultado)

    partes = [p.strip() for p in endereco_str.split('|')]
    partes = [p for p in partes if p] 

    if partes and re.match(r'^\d{8}$', partes[-1]):
        resultado['CEP'] = partes.pop(-1)

    if partes:
        resultado['CIDADE'] = partes.pop(-1)

    if partes:
        resultado['BAIRRO'] = partes.pop(-1)
        
    if partes:
        # --- INÍCIO DA MUDANÇA ---
        # Pega a primeira parte que pode ser o logradouro "sujo"
        logradouro_bruto = partes.pop(0)
        
        # 1. Pega apenas o texto antes da primeira vírgula.
        logradouro_sem_bairro = logradouro_bruto.split(',')[0]
        
        # 2. Remove números que possam estar no final do nome da rua.
        # Ex: "Rua Franklin Távora 263" vira "Rua Franklin Távora"
        logradouro_final = re.sub(r'\s+\d+$', '', logradouro_sem_bairro).strip()
        
        resultado['LOGRADOURO'] = logradouro_final
        # --- FIM DA MUDANÇA ---
        
        numero_encontrado = False
        remanescentes = []
        for parte in partes:
            if parte.isdigit() and not numero_encontrado:
                resultado['NUMERO'] = parte
                numero_encontrado = True
            else:
                remanescentes.append(parte)
        
        if remanescentes:
            resultado['COMPLEMENTO'] = ', '.join(remanescentes)

    return pd.Series(resultado)

# 3. Aplicando a função na coluna 'Endereço'
df_enderecos_tratados = df_bruto['Endereço'].apply(analisar_endereco)

# 4. Juntando as novas colunas ao DataFrame original
df_final = pd.concat([df_bruto.drop('Endereço', axis=1), df_enderecos_tratados], axis=1)

df_final.columns = [
    col.upper().replace(' ', '_').replace('Ç', 'C').replace('Ã', 'A') 
    for col in df_final.columns
]



def remover_acentos(texto):
    """Remove acentos de uma string, retornando a versão sem acentos."""
    texto_normalizado = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in texto_normalizado if unicodedata.category(c) != 'Mn')

# Aplica a limpeza nos nomes das colunas
df_final.columns = [
    remover_acentos(col).upper().replace(' ', '_')
    for col in df_final.columns
]

df_final.to_csv('Token_06_10_2025.txt', sep=';', index=False, encoding='latin1')

existem_duplicatas = df_final.duplicated().any()

if existem_duplicatas:
    print("Sim, o DataFrame possui linhas duplicadas.")
else:
    print("Não, o DataFrame não possui linhas duplicadas.")


numero_de_duplicatas = df_final.duplicated().sum()

print(f"O DataFrame possui {numero_de_duplicatas} linha duplicada.")

load_dotenv()
server = os.getenv('DB_SERVER')
database = os.getenv('DB_DATABASE')
username = os.getenv('DB_USERNAME')
password = os.getenv('DB_PASSWORD')
tabela_destino = 'TB_CRDT_BASE_CONTINGENCIA_entrada'

print(f"Iniciando processo de carga para a tabela '{tabela_destino}'...")

try:
    connection_string = f"mssql+pymssql://{username}:{password}@{server}/{database}"
    engine = create_engine(connection_string)

    with engine.connect() as conn:
        print("Conexão bem-sucedida com o SQL Server!")
        
        transaction = conn.begin()
        
        try:
            # ETAPA 1: Limpar a tabela
            print(f"Limpando a tabela '{tabela_destino}'...")
            conn.execute(text(f'TRUNCATE TABLE {tabela_destino}'))
            print("Tabela limpa com sucesso.")

            # ETAPA 2: Carregar o DataFrame para a tabela
            print(f"Carregando {len(df_final)} registros para a tabela...")
            df_final.to_sql(
                name=tabela_destino,
                con=conn,
                if_exists='append',
                index=False,
                chunksize=1000
            )
            print("DataFrame carregado com sucesso.")

            # ETAPA 3: Confirmar a transação (salva tudo)
            transaction.commit()
            print("\nCarga de dados concluída e transação confirmada com sucesso!")

        except Exception as e_exec:
            print(f"Ocorreu um erro durante a operação: {e_exec}")
            transaction.rollback()
            print("Transação revertida (rollback). Nenhum dado foi alterado.")

except Exception as e:
    print(f"Falha na conexão ou na criação da engine: {e}")

sql_consolidacao = """
INSERT INTO [TB_CRDT_BASE_CONTINGENCIA_CONSOLIDADA] (
    TOKEN, STATUS, CODIGO_DA_DECISAO, STATUS_DA_DECISAO, PLANO, DOCUMENTO,
    TIPO, ID_DA_PROPOSTA, ORIGEM, DATA_DA_ANALISE, PDV, UF, LOGRADOURO,
    NUMERO, COMPLEMENTO, BAIRRO, CIDADE, CEP
)
SELECT 
    TOKEN, STATUS, CODIGO_DA_DECISAO, STATUS_DA_DECISAO, PLANO, DOCUMENTO,
    TIPO, ID_DA_PROPOSTA, ORIGEM, DATA_DA_ANALISE, PDV, UF, LOGRADOURO,
    NUMERO, COMPLEMENTO, BAIRRO, CIDADE, CEP
FROM (
    SELECT 
        A.*,
        B.ID_DA_PROPOSTA as conf
    FROM 
        TB_CRDT_BASE_CONTINGENCIA_ENTRADA A 
    LEFT JOIN 
        [TB_CRDT_BASE_CONTINGENCIA_CONSOLIDADA] B ON A.ID_DA_PROPOSTA = B.ID_DA_PROPOSTA
) as SubQuery
WHERE 
    conf IS NULL
"""



# Carregar variáveis de ambiente do arquivo .env
load_dotenv()
server = os.getenv('DB_SERVER')
database = os.getenv('DB_DATABASE')
username = os.getenv('DB_USERNAME')
password = os.getenv('DB_PASSWORD')

print("Iniciando processo de consolidação de dados...")

try:
    # Criar a engine de conexão
    connection_string = f"mssql+pymssql://{username}:{password}@{server}/{database}"
    engine = create_engine(connection_string)

    # Conectar e executar a query dentro de uma transação
    with engine.connect() as conn:
        print("Conexão bem-sucedida com o SQL Server!")
        
        transaction = conn.begin()
        
        try:
            print("Executando query para inserir novos registros...")
            
            # 2. Executar a query usando a função text()
            resultado = conn.execute(text(sql_consolidacao))
            
            # O .rowcount informa quantas linhas foram afetadas (inseridas)
            print(f"{resultado.rowcount} novos registros foram inseridos com sucesso.")
            
            # 3. Confirmar a transação
            transaction.commit()
            print("Processo de consolidação concluído e transação confirmada!")

        except Exception as e_exec:
            print(f"Ocorreu um erro durante a execução da query: {e_exec}")
            transaction.rollback()
            print("Transação revertida (rollback). Nenhum dado foi alterado.")

except Exception as e:
    print(f"Falha na conexão ou na criação da engine: {e}")

