import pandas as pd
import json
import os
from itertools import product

def carregar_municipios_do_geojson(caminho_geojson, prefixo_estado):
    """Varre o GeoJSON nacional e extrai os municípios correspondentes."""
    if not os.path.exists(caminho_geojson):
        return {}
        
    with open(caminho_geojson, 'r', encoding='utf-8') as f:
        geo_data = json.load(f)
        
    municipios = {}
    for feature in geo_data['features']:
        props = feature.get('properties', {})
        codigo = str(props.get('CD_MUN', props.get('CD_GEOCMU', props.get('codarea', feature.get('id', '')))))
        
        if codigo and codigo.startswith(prefixo_estado):
            cod_6 = codigo[:6]
            nome = props.get('NM_MUN', props.get('NM_MUNICIP', f"Município {cod_6}"))
            municipios[nome] = cod_6
            
    return dict(sorted(municipios.items()))


def preparar_dados_para_api(caminho_csv, caminho_geojson, codigos_municipios, anos, meses):
    """
    Processa a matriz de dados limpos, realiza o preenchimento de zeros temporal,
    cruza com a malha espacial e estrutura as informações em formatos JSON nativos
    para consumo direto por bibliotecas frontend (Leaflet e gráficos JS).
    """
    # Conversão explícita para garantir a compatibilidade de comparação de strings
    codigos_municipios = [str(c) for c in codigos_municipios]
    
    # Leitura e padronização da tabela de dados filtrados
    df_mapa = pd.read_csv(caminho_csv)
    df_mapa['MUNIC_RES'] = df_mapa['MUNIC_RES'].astype(str)
    
    if 'ano' not in df_mapa.columns: df_mapa['ano'] = anos[0]
    if 'mes' not in df_mapa.columns: df_mapa['mes'] = meses[0]
    if 'qtd_internacoes' not in df_mapa.columns: df_mapa['qtd_internacoes'] = 0
    
    df_mapa['mes_str'] = df_mapa['mes'].astype(str).str.zfill(2)
    df_mapa['periodo'] = df_mapa['ano'].astype(str) + "-" + df_mapa['mes_str']

    # Estruturação e preenchimento da matriz temporal completa (Zero-filling)
    periodos_esperados = sorted([f"{ano}-{str(mes).zfill(2)}" for ano in anos for mes in meses])
    grid = pd.DataFrame(list(product(codigos_municipios, periodos_esperados)), columns=['MUNIC_RES', 'periodo'])
    
    df_completo = pd.merge(grid, df_mapa[['MUNIC_RES', 'periodo', 'qtd_internacoes']], on=['MUNIC_RES', 'periodo'], how='left')
    df_completo['qtd_internacoes'] = df_completo['qtd_internacoes'].fillna(0).astype(int)
    
    # Carregamento da malha de dados espaciais GeoJSON
    with open(caminho_geojson, 'r', encoding='utf-8') as f:
        geo_brasil = json.load(f)
        
    features_filtradas = []
    nomes_municipios_dinamico = {}
    
    # Acoplamento das métricas estatísticas dentro da estrutura de feições do GeoJSON
    for feature in geo_brasil['features']:
        props = feature.get('properties', {})
        codigo_bruto = str(props.get('CD_MUN', props.get('CD_GEOCMU', props.get('codarea', feature.get('id', '')))))
        
        if codigo_bruto:
            cod_6 = codigo_bruto[:6]
            if cod_6 in codigos_municipios:
                feature['properties']['id_6'] = cod_6
                nome_cidade = props.get('NM_MUN', props.get('NM_MUNICIP', f"Mun_{cod_6}"))
                nomes_municipios_dinamico[cod_6] = nome_cidade
                
                # Isolamento do histórico temporal do município específico
                df_mun = df_completo[df_completo['MUNIC_RES'] == cod_6]
                historico_casos = dict(zip(df_mun['periodo'], df_mun['qtd_internacoes']))
                
                # Injeção das propriedades dinâmicas e o total consolidado para leitura do JS
                feature['properties']['historico'] = historico_casos
                feature['properties']['total_acumulado'] = int(df_mun['qtd_internacoes'].sum())
                
                features_filtradas.append(feature)

    geo_brasil['features'] = features_filtradas
    
    # Formatação dos dados agregados para alimentação do gráfico de linhas do painel
    df_completo['Município'] = df_completo['MUNIC_RES'].map(nomes_municipios_dinamico)
    df_linha = df_completo.groupby(['periodo', 'Município'])['qtd_internacoes'].sum().reset_index()
    dados_serie_temporal = df_linha.to_dict(orient='records')
    
    # Retorno estruturado do dicionário para a rota de API no Flask
    return {
        "geojson": geo_brasil,
        "periodos": periodos_esperados,
        "serie_temporal": dados_serie_temporal
    }