// Dicionário de Doenças
const DICIONARIO_CIDS = {
    "A90": "Dengue",
    "J12": "Pneumonia Viral",
    "I10": "Hipertensão Essencial",
    "E11": "Diabetes Mellitus Tipo 2",
    "J45": "Asma",
    "A92": "Chikungunya"
};

var map = L.map('mapa').setView([-27.242, -50.218], 7);
L.tileLayer('https://{s}.basemaps.cartocdn.com/light_nolabels/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; OpenStreetMap &copy; CartoDB',
    subdomains: 'abcd',
    maxZoom: 19
}).addTo(map);

var geojsonLayer;
var periodosGlobais = [];
var timerPlay = null;
var maxCasosGlobal = 0;
var mapLegend = null;

var meuGraficoInstancia = null; 
var dadosEstatisticosGlobais = null;

var municipiosAtuais = [];
var selectCidades = document.getElementById('cidades');
var choicesCidades = new Choices(selectCidades, {
    removeItemButton: true,
    searchPlaceholderValue: 'Digite a cidade...',
    placeholderValue: 'Selecione os municípios',
    noResultsText: 'Nenhuma encontrada',
    itemSelectText: 'Adicionar',
    shouldSort: false 
});

document.addEventListener("DOMContentLoaded", function() { carregarCidades(); });

function carregarCidades() {
    const estado = document.getElementById('estado').value;
    choicesCidades.clearStore();
    municipiosAtuais = []; // Zera a lista quando muda de estado
    if (!estado) return;

    fetch(`/api/municipios/${estado}`)
        .then(response => response.json())
        .then(data => {
            let opcoesCidades = Object.entries(data).map(([nome, codigo]) => {
                municipiosAtuais.push(codigo); // Salva o código na nossa lista global
                return { value: codigo, label: nome };
            });
            choicesCidades.setChoices(opcoesCidades, 'value', 'label', true);
        });
}

function getColor(d) {
    if (d === 0) return '#e4e4e4';
    if (maxCasosGlobal <= 5) {
        return d >= 4 ? '#800026' : d >= 3 ? '#BD0026' : d >= 2 ? '#E31A1C' : d >= 1 ? '#FC4E2A' : '#FD8D3C';
    }
    return d >= maxCasosGlobal * 0.8 ? '#800026' :
           d >= maxCasosGlobal * 0.6 ? '#BD0026' :
           d >= maxCasosGlobal * 0.4 ? '#E31A1C' :
           d >= maxCasosGlobal * 0.2 ? '#FC4E2A' : '#FD8D3C';
}

function construirLegenda() {
    if (mapLegend) { map.removeControl(mapLegend); }
    mapLegend = L.control({position: 'bottomright'});
    mapLegend.onAdd = function (map) {
        var div = L.DomUtil.create('div', 'legend');
        div.innerHTML = '<h6>Internações/Mês</h6>';
        if (maxCasosGlobal === 0) {
            div.innerHTML += '<i style="background:#e4e4e4"></i> Nenhum registro';
            return div;
        }
        var cortes = [0, Math.ceil(maxCasosGlobal * 0.2), Math.ceil(maxCasosGlobal * 0.4), Math.ceil(maxCasosGlobal * 0.6), Math.ceil(maxCasosGlobal * 0.8)];
        var unicos = [...new Set(cortes)].sort((a,b) => a-b);

        for (var i = 0; i < unicos.length; i++) {
            if (unicos[i] === 0) continue; 
            var valorAtual = unicos[i];
            var proximoValor = unicos[i + 1];
            var rotulo = proximoValor ? (valorAtual === proximoValor - 1 ? valorAtual : valorAtual + ' &ndash; ' + (proximoValor - 1)) : (valorAtual === maxCasosGlobal ? maxCasosGlobal : valorAtual + ' a ' + maxCasosGlobal);
            div.innerHTML += '<i style="background:' + getColor(valorAtual) + '"></i> ' + rotulo + '<br>';
        }
        div.innerHTML += '<i style="background:' + getColor(0) + '"></i> 0 casos';
        return div;
    };
    mapLegend.addTo(map);
}

function atualizarMapaPeloSlider() {
    if (!geojsonLayer || periodosGlobais.length === 0) return;
    let indice = document.getElementById('slider-temporal').value;
    let mesAtual = periodosGlobais[indice]; 
    let [ano, mes] = mesAtual.split('-');
    document.getElementById('mes-label').innerText = `${mes}/${ano}`;

    geojsonLayer.eachLayer(function(layer) {
        let feature = layer.feature;
        let casosNoMes = feature.properties.historico[mesAtual] || 0;
        layer.setStyle({ fillColor: getColor(casosNoMes), fillOpacity: 0.85 });
        layer.bindPopup(
            "<div style='text-align:center; color:#333;'>" +
            "<b style='font-size:1.1em;'>" + feature.properties.NM_MUN + "</b><hr style='margin:5px 0; border-color:#ccc;'>" +
            "Casos em <b>" + mes + "/" + ano + "</b>: <span style='font-size:1.3em; color:#d32f2f; font-weight:bold;'>" + casosNoMes + "</span><br>" +
            "<small style='color:#666;'>Acumulado no Período Inteiro: " + feature.properties.total_acumulado + "</small>" +
            "</div>"
        );
    });
}

function reproduzirMapa() {
    let slider = document.getElementById('slider-temporal');
    let btn = document.getElementById('btn-play');
    if (timerPlay) { clearInterval(timerPlay); timerPlay = null; btn.innerHTML = "▶️ Play"; return; }
    btn.innerHTML = "⏸️ Pause";
    if (parseInt(slider.value) === parseInt(slider.max)) { slider.value = 0; atualizarMapaPeloSlider(); }
    timerPlay = setInterval(() => {
        let valorAtual = parseInt(slider.value);
        let maximo = parseInt(slider.max);
        if (valorAtual < maximo) { slider.value = valorAtual + 1; atualizarMapaPeloSlider(); } 
        else { clearInterval(timerPlay); timerPlay = null; btn.innerHTML = "▶️ Play"; }
    }, 1500); 
}

function renderizarGrafico(periodos, serieTemporal) {
    document.getElementById('painel-grafico').classList.remove('d-none');
    
    if (meuGraficoInstancia) { meuGraficoInstancia.destroy(); }

    const ctx = document.getElementById('graficoTemporal').getContext('2d');
    const municipiosUnicos = [...new Set(serieTemporal.map(d => d.Município))];
    const dadosLinhas = [];
    const totaisPorMes = Array(periodos.length).fill(0);

    const labelsFormatados = periodos.map(p => {
        let [ano, mes] = p.split('-');
        return `${mes}/${ano}`;
    });

    municipiosUnicos.forEach((mun, index) => {
        const linhaMun = serieTemporal.filter(d => d.Município === mun);
        
        const valores = periodos.map((periodo, i) => {
            const ponto = linhaMun.find(d => d.periodo === periodo);
            const valor = ponto ? ponto.qtd_internacoes : 0;
            totaisPorMes[i] += valor; 
            return valor;
        });

        const hue = (index * 137.508) % 360; 
        const cor = `hsl(${hue}, 65%, 50%)`;

        dadosLinhas.push({
            label: mun,
            data: valores,
            borderColor: cor,
            backgroundColor: cor,
            borderWidth: 2,
            tension: 0.1,
            pointRadius: 3
        });
    });

    dadosLinhas.push({
        label: 'Total Geral (Todos)',
        data: totaisPorMes,
        borderColor: '#212529',
        backgroundColor: '#212529',
        borderWidth: 4,
        borderDash: [5, 5], 
        tension: 0.1,
        pointRadius: 5
    });

    meuGraficoInstancia = new Chart(ctx, {
        type: 'line',
        data: { labels: labelsFormatados, datasets: dadosLinhas },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 6, boxHeight: 6, padding: 20 } },
                tooltip: { mode: 'index', intersect: false }
            },
            scales: { y: { beginAtZero: true, title: { display: true, text: 'Nº de Internações' } } }
        }
    });
}

function baixarDadosCSV() {
    if (!dadosEstatisticosGlobais) return;
    const periodosUnicos = [...new Set(dadosEstatisticosGlobais.map(d => d.periodo))].sort();
    const cabecalhoPeriodos = periodosUnicos.map(p => { let [ano, mes] = p.split('-'); return `${mes}/${ano.slice(-2)}`; });
    const municipiosUnicos = [...new Set(dadosEstatisticosGlobais.map(d => d.Município))].sort();

    let csvContent = "data:text/csv;charset=utf-8,\uFEFF";
    csvContent += "Mun;" + cabecalhoPeriodos.join(";") + "\n";

    municipiosUnicos.forEach(mun => {
        let linha = [mun]; 
        periodosUnicos.forEach(periodo => {
            const dado = dadosEstatisticosGlobais.find(d => d.Município === mun && d.periodo === periodo);
            const valor = dado ? dado.qtd_internacoes : 0;
            linha.push(valor);
        });
        csvContent += linha.join(";") + "\n";
    });

    const uf = document.getElementById('estado').value || 'UF';
    const cid = document.getElementById('cid').value.toUpperCase() || 'CID';
    
    // NOVA FORMA DE PEGAR A DATA PARA O NOME DO ARQUIVO
    const dataInicio = `${document.getElementById('ano_inicio').value}-${document.getElementById('mes_inicio').value}`;
    const dataFim = `${document.getElementById('ano_fim').value}-${document.getElementById('mes_fim').value}`;
    
    const nomeArquivo = `SIH_${uf}_${cid}_${dataInicio}_a_${dataFim}.csv`;

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", nomeArquivo);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function processarDados() {
    const cidadesSelecionadas = choicesCidades.getValue(true);
    if (cidadesSelecionadas.length === 0) {
        alert("Por favor, selecione ao menos um município.");
        return;
    }

    document.getElementById('loading').style.display = 'block';
    
   // Atualiza o Título do Mapa Dinamicamente
    const cidDigitado = document.getElementById('cid').value.toUpperCase();
    const nomeDigitado = document.getElementById('nome_doenca_custom').value.trim();
    
    // Lógica de prioridade: 
    // 1º O que o usuário digitou na caixinha nova.
    // 2º O dicionário interno do sistema.
    // 3º O próprio código CID.
    const nomeDaDoenca = nomeDigitado !== "" ? nomeDigitado : (DICIONARIO_CIDS[cidDigitado] || `CID: ${cidDigitado}`);
    
    document.getElementById('titulo-mapa').innerHTML = `Distribuição Espacial das Internações: <span class="text-primary">${nomeDaDoenca}</span>`;
    
    // NOVA LÓGICA DE DATAS
    const strInicio = `${document.getElementById('ano_inicio').value}-${document.getElementById('mes_inicio').value}`;
    const strFim = `${document.getElementById('ano_fim').value}-${document.getElementById('mes_fim').value}`;

    // Trava de segurança contra erro de preenchimento
    if (new Date(strFim) < new Date(strInicio)) {
        alert("O período final não pode ser anterior ao período inicial.");
        document.getElementById('loading').style.display = 'none';
        return;
    }

    const payload = {
        estado: document.getElementById('estado').value,
        periodo_inicio: strInicio,
        periodo_fim: strFim,
        cid: cidDigitado,
        codigos_cidades: cidadesSelecionadas
    };

    fetch('/api/processar', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
    })
    .then(response => {
        if (!response.ok) throw new Error("Erro no processamento dos dados.");
        return response.json();
    })
    .then(data => {
        if (geojsonLayer) { map.removeLayer(geojsonLayer); }
        periodosGlobais = data.periodos;
        maxCasosGlobal = 0;
        data.geojson.features.forEach(f => {
            let valoresMesAMes = Object.values(f.properties.historico);
            if (valoresMesAMes.length > 0) {
                let picoDoMunicipio = Math.max(...valoresMesAMes);
                if (picoDoMunicipio > maxCasosGlobal) maxCasosGlobal = picoDoMunicipio;
            }
        });

        construirLegenda();

        geojsonLayer = L.geoJSON(data.geojson, {
            style: function (feature) {
                return { weight: 1.2, opacity: 1, color: '#666', fillOpacity: 0.85 };
            }
        }).addTo(map);

        map.fitBounds(geojsonLayer.getBounds());
        document.getElementById('timeline-box').style.display = 'flex';
        
        let slider = document.getElementById('slider-temporal');
        slider.min = 0; slider.max = periodosGlobais.length - 1; slider.value = 0; 
        atualizarMapaPeloSlider();

        renderizarGrafico(data.periodos, data.serie_temporal);

        dadosEstatisticosGlobais = data.serie_temporal;
        document.getElementById('btn-download').classList.remove('d-none'); 

        document.getElementById('loading').style.display = 'none';
    })
    .catch(err => {
        alert(err.message);
        document.getElementById('loading').style.display = 'none';
    });
}

function selecionarTodosMunicipios() {
    if (municipiosAtuais.length > 0) {
        // O setChoiceByValue preenche a caixinha com todos os valores do array automaticamente
        choicesCidades.setChoiceByValue(municipiosAtuais);
    } else {
        alert("Selecione um estado primeiro.");
    }
}

function limparMunicipios() {
    // Remove todos os itens selecionados da caixinha
    choicesCidades.removeActiveItems();
}