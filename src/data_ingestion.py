import os
import ftplib
import pandas as pd
import pyreaddbc
from dbfread import DBF

# Abre o caminho deste arquivo, e o segundo dirname sobe um nível (vai para a raiz do projeto)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Configuração dinâmica do diretório do seu pipeline de dados
PASTA_DESTINO = os.path.join(BASE_DIR, "data", "raw")

def extrair_mes_sih(estado, ano, mes, cid_alvo):
    """
    Baixa um único mês do FTP, converte e filtra por CID.
    """
    ano_curto = str(ano)[-2:]
    nome_arquivo = f"RD{estado}{ano_curto}{mes:02d}.dbc"
    nome_dbf = f"RD{estado}{ano_curto}{mes:02d}.dbf"
    
    try:
        ftp = ftplib.FTP('ftp.datasus.gov.br')
        ftp.login()
        ftp.cwd('/dissemin/publicos/SIHSUS/200801_/Dados')
        
        with open(nome_arquivo, 'wb') as f:
            ftp.retrbinary(f"RETR {nome_arquivo}", f.write)
        ftp.quit()
    except Exception as e:
        print(f"  -> Período {mes:02d}/{ano} não encontrado ou FTP instável: {e}")
        return None

    try:
        pyreaddbc.dbc2dbf(nome_arquivo, nome_dbf)
        dbf = DBF(nome_dbf, encoding="iso-8859-1")
        df_sih = pd.DataFrame(iter(dbf))
    except Exception as e:
        print(f"  -> Falha na conversão do arquivo {nome_arquivo}: {e}")
        df_sih = None
    finally:
        # Garante a limpeza dos arquivos temporários locais
        if os.path.exists(nome_arquivo): os.remove(nome_arquivo)
        if os.path.exists(nome_dbf): os.remove(nome_dbf)

    if df_sih is None or df_sih.empty:
        return None

    # Filtragem pelo CID informado
    if 'DIAG_PRINC' in df_sih.columns:
        df_sih['DIAG_PRINC'] = df_sih['DIAG_PRINC'].astype(str)
        df_filtrado = df_sih[df_sih['DIAG_PRINC'].str.startswith(cid_alvo, na=False)]
        
        if not df_filtrado.empty and 'MUNIC_RES' in df_filtrado.columns:
            df_agrupado = df_filtrado.groupby('MUNIC_RES').size().reset_index(name='qtd_internacoes')
            df_agrupado['estado'] = estado
            df_agrupado['ano'] = ano
            df_agrupado['mes'] = mes
            df_agrupado['cid'] = cid_alvo
            return df_agrupado

    return None


def pipeline_extracao_sih(estado, anos, meses, cid_alvo):
    """
    Gerencia a extração em lote para múltiplos anos e meses.
    """
    # Garante de forma automatizada que a pasta 'data/raw' existe no seu HD
    os.makedirs(PASTA_DESTINO, exist_ok=True)
    
    dataframes_totais = []
    
    # Loop aninhado: itera sobre cada ano e depois cada mês
    for ano in anos:
        print(f"\n--- Processando Ano: {ano} ---")
        for mes in meses:
            print(f"Iniciando: {mes:02d}/{ano}")
            df_mes = extrair_mes_sih(estado, ano, mes, cid_alvo)
            
            if df_mes is not None and not df_mes.empty:
                dataframes_totais.append(df_mes)
                print(f"  -> Sucesso: Dados extraídos para {mes:02d}/{ano}")
                
    if dataframes_totais:
        df_final = pd.concat(dataframes_totais, ignore_index=True)
        
        # Nome dinâmico para o arquivo com base nos parâmetros inseridos
        nome_csv = f"sih_{estado}_{anos[0]}_a_{anos[-1]}_CID_{cid_alvo}.csv"
        caminho_completo = os.path.join(PASTA_DESTINO, nome_csv)
        
        df_final.to_csv(caminho_completo, index=False)
        print(f"\n=========================================")
        print(f"Pipeline concluído!")
        print(f"Arquivo salvo em: {caminho_completo}")
        print(f"Total de registros consolidados: {df_final['qtd_internacoes'].sum()}")
        print(f"=========================================")
        return caminho_completo
    else:
        print("\nNenhum dado pôde ser extraído no período selecionado.")
        return None


# --- Configurações para a Execução Automatizada ---
if __name__ == "__main__":
    # Estes parâmetros simulam o que o usuário vai escolher na futura interface gráfica
    estado_usuario = 'SC'
    anos_usuario = [2025]  # Aceita múltiplos anos na lista
    meses_usuario = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    cid_usuario = 'A90' 

    pipeline_extracao_sih(estado_usuario, anos_usuario, meses_usuario, cid_usuario)