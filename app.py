from flask import Flask, render_template, request, jsonify
import os
from datetime import datetime
from src.data_ingestion import pipeline_extracao_sih
from src.data_cleaning import limpar_dados_dinamicos
from src.spatial_analysis import carregar_municipios_do_geojson, preparar_dados_para_api

app = Flask(__name__)

# Descobre dinamicamente a pasta raiz do projeto onde o app.py está guardado
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Constrói os caminhos a partir da raiz
CAMINHO_GEOJSON = os.path.join(BASE_DIR, "data", "spatial", "BR_Municipios_2022.geojson")
PASTA_BRUTA = os.path.join(BASE_DIR, "data", "raw")

# Lista completa de estados brasileiros e seus respectivos prefixos de código IBGE
PREFIXOS_ESTADOS = {
    "AC": "12", "AL": "27", "AM": "13", "AP": "16", "BA": "29", "CE": "23",
    "DF": "53", "ES": "32", "GO": "52", "MA": "21", "MG": "31", "MS": "50",
    "MT": "51", "PA": "15", "PB": "25", "PE": "26", "PI": "22", "PR": "41",
    "RJ": "33", "RN": "24", "RO": "11", "RR": "14", "RS": "43", "SC": "42",
    "SE": "28", "SP": "35", "TO": "17"
}

@app.route('/')
def index():
    # Passa a lista de estados para preencher o select do HTML dinamicamente
    estados_ordenados = sorted(list(PREFIXOS_ESTADOS.keys()))
    return render_template('index.html', estados=estados_ordenados)

@app.route('/api/municipios/<estado>')
def get_municipios(estado):
    """Rota acionada via JavaScript quando o usuário altera o estado na tela"""
    prefixo = PREFIXOS_ESTADOS.get(estado.upper(), "42")
    cidades = carregar_municipios_do_geojson(CAMINHO_GEOJSON, prefixo)
    return jsonify(cidades)

@app.route('/api/processar', methods=['POST'])
def processar_dados():
    dados = request.json
    
    estado = dados.get('estado')
    periodo_inicio = dados.get('periodo_inicio')  # Recebe 'YYYY-MM'
    periodo_fim = dados.get('periodo_fim')        # Recebe 'YYYY-MM'
    cid = dados.get('cid').upper()
    codigos_cidades = dados.get('codigos_cidades')

    if not estado or not periodo_inicio or not periodo_fim or not codigos_cidades:
        return jsonify({"erro": "Parâmetros incompletos. Verifique os filtros."}), 400

    # 1. TRATAMENTO DO PERÍODO TEMPORAL
    dt_ini = datetime.strptime(periodo_inicio, '%Y-%m')
    dt_fim = datetime.strptime(periodo_fim, '%Y-%m')
    
    # Descobre os anos envolvidos no intervalo escolhido
    anos = sorted(list(set(range(dt_ini.year, dt_fim.year + 1))))
    
    # Monta a lista de meses com base no intervalo
    if len(anos) == 1:
        meses = list(range(dt_ini.month, dt_fim.month + 1))
    else:
        # Se cruzar mais de um ano, o pipeline original itera em lote de 1 a 12
        meses = list(range(1, 13))

    # 2. SISTEMA DE CACHE LOCAL (Evita downloads redundantes)
    nome_esperado_bruto = f"sih_{estado}_{anos[0]}_a_{anos[-1]}_CID_{cid}.csv"
    caminho_bruto_esperado = os.path.join(PASTA_BRUTA, nome_esperado_bruto)
    
    if os.path.exists(caminho_bruto_esperado):
        print(f"[CACHE] Arquivo local identificado: {nome_esperado_bruto}. Pulando FTP!")
        caminho_bruto = caminho_bruto_esperado
    else:
        print(f"[FTP] Arquivo não encontrado localmente. Iniciando download do DATASUS...")
        caminho_bruto = pipeline_extracao_sih(estado, anos, meses, cid)
    
    if not caminho_bruto or not os.path.exists(caminho_bruto):
        return jsonify({"erro": "Não foi possível obter os dados do DATASUS para o período."}), 400

    # 3. RECORTE ESPACIAL E PREPARAÇÃO DOS DADOS
    nome_csv = os.path.basename(caminho_bruto)
    caminho_limpo = limpar_dados_dinamicos(nome_csv, codigos_cidades)

    if not caminho_limpo:
        return jsonify({"erro": "Falha no processamento ou recorte dos municípios."}), 500

    # Estrutura o GeoJSON final com o histórico de internações mapeado
    resultado = preparar_dados_para_api(caminho_limpo, CAMINHO_GEOJSON, codigos_cidades, anos, meses)

    return jsonify(resultado)

if __name__ == '__main__':
    app.run(debug=True)