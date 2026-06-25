import os
import pandas as pd

# Sobe um nível para sair da pasta 'src' e alcançar a raiz do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASTA_BRUTA = os.path.join(BASE_DIR, "data", "raw")
PASTA_PROCESSADA = os.path.join(BASE_DIR, "data", "processed")

def limpar_dados_dinamicos(nome_arquivo_bruto, codigos_municipios):
    """
    Filtra o arquivo bruto do SIH utilizando uma lista dinâmica de códigos IBGE de 6 dígitos.
    """
    caminho_entrada = os.path.join(PASTA_BRUTA, nome_arquivo_bruto)
    
    if not os.path.exists(caminho_entrada):
        print(f"Erro: O arquivo '{nome_arquivo_bruto}' não foi encontrado.")
        return None
        
    df_bruto = pd.read_csv(caminho_entrada)
    df_bruto['MUNIC_RES'] = df_bruto['MUNIC_RES'].astype(str)
    
    # Aplica o filtro espacial restrito aos municípios selecionados na interface
    df_filtrado = df_bruto[df_bruto['MUNIC_RES'].isin(codigos_municipios)]
    
    # Se nenhuma internação ocorreu no período/municípios, cria uma estrutura vazia estruturada
    if df_filtrado.empty:
        df_filtrado = pd.DataFrame(columns=['MUNIC_RES', 'qtd_internacoes', 'estado', 'ano', 'mes', 'cid'])
        
    os.makedirs(PASTA_PROCESSADA, exist_ok=True)
    
    nome_saida = nome_arquivo_bruto.replace(".csv", "_filtrado_custom.csv")
    caminho_saida = os.path.join(PASTA_PROCESSADA, nome_saida)
    
    df_filtrado.to_csv(caminho_saida, index=False)
    return caminho_saida