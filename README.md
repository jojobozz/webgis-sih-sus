# 🗺️ SIG Hospitalar SUS: Monitoramento Dinâmico de Internações

Este projeto é uma aplicação **WebGIS** desenvolvida em Python para a extração, processamento e visualização espacial interativa de dados de saúde pública do Brasil. 

A ferramenta automatiza o consumo de microdados do **SIH/SUS (Sistema de Informações Hospitalares)** diretamente dos servidores governamentais e cruza essas informações com malhas territoriais do **IBGE**, gerando painéis epidemiológicos, mapas animados (timelapse) e análises de tendência temporal.


## 🎓 Contexto Acadêmico

Este projeto foi desenvolvido como parte das atividades avaliativas da seguinte estrutura curricular:
* **Instituição:** Instituto Federal de Santa Catarina (IFSC)
* **Curso:** Técnico de Geoprocessamento
* **Disciplina:** PAG014903 - Programação Aplicada ao Geoprocessamento
* **Professor Ministrante:** Prof. Arthur Peixoto Berbert Lima
* **Semestre:** 2026/1


## ✨ Principais Funcionalidades

* **Extração Automatizada (Ingestão):** Conexão direta via FTP com o DATASUS, contornando instabilidades de APIs de terceiros e baixando os arquivos DBC brutos do período selecionado.
* **Inteligência Espacial & WebGIS:** Renderização dinâmica das fronteiras municipais utilizando **Leaflet.js** integrada a uma linha do tempo interativa (timelapse) para demonstrar a dispersão geográfica de CIDs (doenças) ao longo dos meses.
* **Análise de Tendência Temporal:** Gráficos de linha dinâmicos gerados via **Chart.js** que dissecam o comportamento das internações mês a mês, permitindo a comparação direta entre municípios selecionados e exibindo uma curva de totalização geral.
* **Cache Inteligente:** O sistema identifica se os dados brutos já foram baixados no HD, evitando downloads redundantes e acelerando a renderização do dashboard para segundos.
* **Exportação de Dados:** Funcionalidade nativa para que o usuário baixe a matriz de dados final estruturada em `.csv` para uso em softwares Desktop (como QGIS ou Excel).


## 📂 Arquitetura do Projeto

O projeto segue uma arquitetura modular orientada a dados (Data-Driven) integrada ao ecossistema Flask:

```text
📦 PROJETO/
├── 📄 app.py                    # Servidor Backend (API Flask e rotas)
├── 📂 src/                      # Módulos core de processamento de dados
│   ├── 📄 data_ingestion.py     # Lógica de conexão FTP e conversão DBC para DataFrame
│   ├── 📄 data_cleaning.py      # Filtros espaciais dinâmicos baseados no GeoJSON
│   └── 📄 spatial_analysis.py   # Estruturação estatística do GeoJSON para consumo da API
├── 📂 data/                     # Diretório local de armazenamento de dados
│   ├── 📂 raw/                  # Arquivos CSV brutos extraídos do DATASUS (Cache)
│   ├── 📂 processed/            # Tabelas limpas, filtradas e estruturadas (Zero-filled)
│   └── 📂 spatial/              # Malha territorial (ex: BR_Municipios_2022.geojson)
└── 📂 templates/                # Pasta obrigatória para arquivos HTML do Flask
    └── 📄 index.html            # Interface Gráfica (HTML/CSS + Leaflet & Chart.js)
```

## 🚀 Como Executar o Projeto

### 1. Pré-requisitos e Instalação

* **Versão do Python:** É necessário utilizar obrigatoriamente o **Python 3.11** (garantindo total compatibilidade com as bibliotecas e com o ambiente WinPython estruturado).

Para manter o seu ambiente organizado e isolar as dependências deste painel, configure um ambiente virtual (`venv`) executando os passos abaixo no terminal dentro da pasta raiz do projeto:

**Passo A: Criar o ambiente virtual**

```bash
python -m venv venv
```

**Passo B: Ativar o ambiente virtual**

* No Windows (via Prompt de Comando - CMD):
```cmd
venv\Scripts\activate
```


* No Windows (via PowerShell):
```powershell
.\venv\Scripts\Activate.ps1
```


* No Linux ou macOS:
```bash
source venv/bin/activate
```



*(Quando o ambiente estiver ativo, a sigla `(venv)` aparecerá no início da linha do seu terminal).*

**Passo C: Instalar as dependências**
Com o ambiente devidamente ativado, instale todos os pacotes necessários de uma só vez:

```bash
pip install -r requirements.txt
```

> ⚠️ **Atenção: Malha Territorial Necessária** > 
> Devido ao limite de tamanho do GitHub para arquivos grandes, a malha municipal do Brasil (GeoJSON de ~620MB) não está inclusa diretamente neste repositório, mas é indispensável para o acoplamento dos dados.
> 
> 📥 **[CLIQUE AQUI PARA BAIXAR O GEOJSON NO GOOGLE DRIVE](https://drive.google.com/file/d/1TtN9x56-EzLsVfoM3cNhsDVkN3ZQxhPO/view?usp=sharing)**
> 
> Após realizar o download, certifique-se de salvar o arquivo exato na seguinte pasta do projeto:
> `data/spatial/BR_Municipios_2022.geojson`

### 2. Inicializando o Servidor Web

Execute o arquivo principal diretamente pelo terminal na raiz do projeto:

```bash
python app.py
```

O servidor local será inicializado. Para abrir o painel de monitoramento interativo, abra o seu navegador padrão e acesse o endereço:
👉 **`http://127.0.0.1:5000`**

---

## 📊 Como Utilizar o Dashboard

1. **Filtro Temporal e Clínico:** No menu lateral esquerdo, selecione o Estado da federação, o(s) Ano(s), os Meses desejados e digite o código da doença (ex: `A90` para Dengue).
2. **Seleção de Municípios:** O sistema lerá a malha do IBGE e listará todos os municípios do estado escolhido. Selecione as cidades que compõem a sua região de estudo.
3. **Processamento:** Clique no botão de processar. O sistema fará o download via FTP (ou usará o cache local), limpará os dados e renderizará o mapa e os gráficos em tela de forma automatizada.
4. **Interação:** Dê o *Play* na linha do tempo sob o mapa para ver a animação espacial ou interaja com a legenda do gráfico de linhas para isolar cidades específicas e comparar as curvas de tendência.

---

## 🔗 Fontes de Dados

* **Dados Clínicos:** Ministério da Saúde / DATASUS (SIHSUS).
* **Malha Vetorial:** Instituto Brasileiro de Geografia e Estatística (IBGE).
