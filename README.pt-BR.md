<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/site/assets/brand/logo.svg">
    <img src="docs/site/assets/brand/logo-ink.svg" alt="ridgehop" width="420">
  </picture>
</h1>

[English](README.md) · [Español](README.es.md) · **Português**

[![CI](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml/badge.svg)](https://github.com/Joaquincuevas/ridgehop/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ridgehop)](https://pypi.org/project/ridgehop/)
[![Licença: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-49-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->
[![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue.svg)](pyproject.toml)
[![Good first issues](https://img.shields.io/github/issues/Joaquincuevas/ridgehop/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
[![first-timers-only](https://img.shields.io/badge/first--timers--only-friendly-blue.svg)](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only)
[![Validated on 16 reports (preliminary)](https://img.shields.io/badge/validated%20on-16%20reports%20%28preliminary%29-yellow)](docs/accuracy-report.md)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**Will your LoRa link reach? If not, where to hop.**

🗺️ **[Experimente o mapa web](https://ridgehop.org/playground/)** (em inglês): marque dois pontos e veja se o enlace alcança. Sem instalar nada.

Pergunte ao seu agente de IA se o seu enlace LoRa / Meshtastic vai alcançar, e onde colocar o repetidor se não alcançar.
Terreno real e modelo de propagação real, sem chute.

O ridgehop é um servidor [MCP](https://modelcontextprotocol.io). Ele dá ao Claude (ou a qualquer cliente MCP) o terreno
do Copernicus GLO-30 (30 m) e o modelo de propagação Longley-Rice / ITM, com presets para todas as regiões e todos os
modem presets do Meshtastic. Roda no seu computador: sem backend e sem API keys.

**O que ele responde**

- **Este enlace funciona?** Um veredito e a margem em dB, com terreno de 30 m e o modelo ITM, não um alcance no chute.
- **Não funciona. Onde coloco um repetidor?** Locais ordenados que fecham o enlace, ou uma cadeia de até 4 repetidores.
- **Onde a minha malha precisa do próximo nó?** Os nós e enlaces que a malha não pode perder, e onde um nó novo ajuda mais.

[![ridgehop verificando um enlace bloqueado e encontrando um repetidor](docs/demo/promo.gif)](https://github.com/user-attachments/assets/72085a45-4247-4025-b148-a9a904d53c78)

▶ [Assista à demo completa de 47 s](https://github.com/user-attachments/assets/72085a45-4247-4025-b148-a9a904d53c78)

<sub>Execuções reais do ridgehop com os dados de exemplo do repositório. Uma sessão do Claude Code usando o ridgehop, reproduzida a partir do log, está em [`docs/demo/`](docs/demo/).</sub>

### Experimente com um comando

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
```

Só precisa do [uv](https://docs.astral.sh/uv/). Dois pontos em Santiago, no Chile: a resposta é `UNREACHABLE`, −20,1 dB,
com o terreno 157 m acima da linha de visada. Troque `check` por `repeater` para ver onde saltar: um pico de 1.314 m
deixa os dois saltos acima de +44 dB. A primeira execução baixa uns 40 MB de terreno, que ficam em cache. Para perguntar
ao seu agente: `claude mcp add ridgehop -- uvx ridgehop` (outros clientes em [Configuração](#configuração)).

📝 **O artigo (em inglês):** [Predicting LoRa range over real terrain with ITM, and letting your AI agent do it](https://ridgehop.org/posts/itm-lora-range/) · [Atlas de enlaces](https://ridgehop.org/pt-BR/atlas/) · [Site em português](https://ridgehop.org/pt-BR/) · [ITM in 10 minutes](https://ridgehop.org/posts/itm-in-10-minutes/) · [Why the highest hill is not the best repeater site](https://ridgehop.org/posts/why-highest-hill-is-not-best-repeater/) · [LoRa range myths vs terrain](https://ridgehop.org/posts/lora-range-myths-vs-terrain/)

## Try it, no install (Experimente sem instalar)

Abra um mapa interativo direto no navegador — cada um é um único arquivo HTML autocontido gerado por `ridgehop … --html` (funciona sem internet exceto pelos tiles; defina `RIDGEHOP_TILES` para outro provedor). Os tiles do OpenStreetMap, usados por padrão, seguem a [política de uso de tiles do OSM](https://operations.osmfoundation.org/policies/tiles/); se estiverem bloqueados, `RIDGEHOP_TILES` muda para outro servidor:

- [Malha de Santiago (8 nós + repetidor sugerido)](https://ridgehop.org/maps/santiago-mesh.html)
- [Enlace longo: Manquehue ↔ Cerro Chena (30,9 km, +33,3 dB)](https://ridgehop.org/maps/long-link.html)
- [Cobertura: Cerro San Cristóbal (15 km de raio)](https://ridgehop.org/maps/santiago-coverage.html)

## Como contribuir

O ridgehop é novo e é construído de forma aberta. **Código, documentação, traduções, presets e relatos de enlaces reais
contam** (use o modelo [Add your region](https://github.com/Joaquincuevas/ridgehop/issues/new?template=add_region.yml) para propor um enlace em `docs/atlas/cases.yaml`), e cada pessoa que contribui entra na [tabela de contribuidores](#contribuidores).

- 🐣 Seu primeiro PR? As [issues first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) são
  reservadas para quem nunca contribuiu aqui (uma por pessoa), e [sua primeira contribuição em 10 minutos](CONTRIBUTING.pt-BR.md#sua-primeira-contribuicao-em-10-minutos)
  só precisa de um navegador.
- 🟢 [Good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue): cada uma diz quais
  arquivos mexer, o critério de aceite e uma dica. Assuma a issue antes de começar: comente "I'd like to take this" e ela fica atribuída a você; depois
  de 14 dias sem atividade, ela é liberada.
- 📊 Os tempos de resposta são públicos: a issue fixada [Weekly report](https://github.com/Joaquincuevas/ridgehop/labels/weekly-report) lista os PRs
  abertos, o tempo até a primeira revisão e as issues sem resposta, e é atualizada toda segunda-feira.
- ⚡ Sem instalar nada: [![Abrir no GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
  (ou um devcontainer local), depois `uv run pytest -m "not network"`.
- 📡 Não programa? [Relate um enlace real](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml) (posições, alturas, funcionou?) ou adicione um
  JSON como no [guia de relatos de campo](docs/field-reports.md): é o dado mais valioso para a calibração.
  O [dataset](data/field-reports) começa com uma campanha de medição pública no Funchal (Madeira) e um recorde do Meshtastic.
  Veja 18 casos regionais, com a fonte de cada coordenada, em [`docs/atlas/cases.yaml`](docs/atlas/cases.yaml).
- 🗺️ [ROADMAP.md](ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md) (em inglês; do zero ao primeiro PR em 15 minutos, [medido](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt)) ·
  [Discussions](https://github.com/Joaquincuevas/ridgehop/discussions)

## Início rápido

```bash
uvx ridgehop --version                         # ridgehop 0.3.0, direto do PyPI
claude mcp add ridgehop -- uvx ridgehop
claude "Does a Meshtastic node at -33.4261,-70.6106 reach -33.3497,-70.5178? If not, where do I put a repeater?"
```

Precisa do [uv](https://docs.astral.sh/uv/); não é preciso clonar. O ridgehop está no [PyPI](https://pypi.org/project/ridgehop/) e no
[registro oficial de MCP](https://registry.modelcontextprotocol.io/v0.1/servers?search=ridgehop).
A pergunta pode ser feita em português; o agente responde no idioma da conversa.

## CLI

As mesmas respostas no terminal, sem IA. `ridgehop` sozinho continua iniciando o servidor MCP.

```bash
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --html enlace.html [--kml enlace.kml] [--min-height {a,b,both}] [--max-height M]
uvx ridgehop repeater A B [--max-repeaters 3] [--radius KM] [--html repetidor.html]
uvx ridgehop coverage -33.4253,-70.6331 --radius 10 --html cob.html [--png out.png] [--kml out.kml] [--geojson out.geojson]
uvx ridgehop profile A B
uvx ridgehop presets --region ANZ
uvx ridgehop evaluate data/field-reports --report docs/accuracy-report.md --png docs/accuracy-report.png
```

![ridgehop check e repeater no terminal](docs/demo/cli.gif)

Coordenadas no formato `lat,lon`. Todos os comandos aceitam `--json` para scripts. O código de saída é o veredito,
então funciona em scripts e CI: **0** reachable, **1** marginal, **2** unreachable, **3** erro. `check` e `coverage`
aceitam `--site-planner-url` para abrir o mesmo local no [Site Planner do Meshtastic](https://site.meshtastic.org).
`check` também aceita `--min-height {a,b,both}` (até `--max-height`, 30 m por padrão) para encontrar a menor altura de
antena que torna o enlace alcançável.

## API Python

```python
import ridgehop

link = ridgehop.check_link((-33.4261, -70.6106), (-33.3497, -70.5178), preset="meshtastic/ANZ/LONG_FAST")
```

Funções estáveis (`check_link`, `suggest_repeater`, `coverage_map`, `check_mesh`) na
[referência da API](https://ridgehop.org/api/), com notebooks para Colab em [`notebooks/`](notebooks/).

## Sua malha

Dê ao ridgehop os seus nós reais e ele verifica todos os pares: quais enlaces funcionam, quais grupos se comunicam,
quais nós ficam isolados e onde colocar o repetidor que une cada par de grupos.

```bash
uvx ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --html malha.html --kml malha.kml --png malha.png
uvx ridgehop mesh examples/santiago-mesh.json --plan --max-new 3 --explain
uvx ridgehop mesh examples/santiago-mesh.json --preset meshtastic/ANZ/LONG_FAST --coverage --html malha-cobertura.html   # o que a malha inteira cobre e qual nó cobre cada área
uvx --from 'ridgehop[meshtastic]' ridgehop mesh --port /dev/ttyUSB0   # lê as posições do seu próprio rádio
```

![ridgehop mesh com oito nós em Santiago](docs/demo/mesh.gif)

Os nós vêm de um arquivo JSON ou CSV (`name, lat, lon`, e opcionalmente `height_m` e `preset`; também aceita `latitude`, `longitude` e `lng`, sem diferenciar maiúsculas, e se vierem as duas formas vale `lat`/`lon`), ou de um dispositivo
Meshtastic por USB (`--port`) ou TCP (`--host`). No [exemplo de Santiago](examples/santiago-mesh.json), ele detecta que
San José de Maipo, no Cajón del Maipo, não alcança nenhum dos outros sete nós e propõe um ponto a 2.329 m que o une com
+3,0 dB (marginal) no salto mais fraco ([saída completa](docs/launch/runs/v0.2.0-mesh-santiago.json)). Os enlaces são
exportados em GeoJSON, KML e PNG, coloridos por veredito. Até 50 nós por padrão; 50 nós (1.225 enlaces) levaram ~1 s
num notebook ([execução](docs/launch/runs/v0.2.0-mesh-benchmark-50.json)). Agentes usam o mesmo pela tool `mesh_check`.
Ao ler de um dispositivo sem `--preset`, cada nó usa a região e o preset de modem do próprio dispositivo (`meshtastic/<REGION>/<PRESET>`); se ele tiver `use_preset` desligado, nenhuma região definida ou uma combinação de região e preset de modem para a qual o ridgehop não tem preset, o ridgehop usa o preset padrão e mostra um aviso.

## Tools

| Tool | O que responde |
|---|---|
| `link_check(a, b, preset \| freq_mhz, tx_power_dbm, antenna_gain_a_dbi, antenna_gain_b_dbi, cable_loss_db, sensitivity_dbm, height_a_m, height_b_m, clutter?, svg?)` | A alcança B? Veredito (`reachable` ≥ 10 dB, `marginal` 0–10 dB, `unreachable`), margem, perda ITM, potência recebida, Fresnel, obstruções e perda experimental por vegetação/construções com ESA WorldCover (`clutter=True`, CC BY 4.0, desativada por padrão). Com `svg=True` também salva um gráfico SVG do perfil do terreno (terreno com curvatura da Terra, linha de visada, 60 % da primeira zona de Fresnel, obstrução principal) em `~/.cache/ridgehop/coverage/` e retorna `svg_path`. |
| `suggest_repeater(a, b, preset, search_radius_km?, max_repeaters?, candidates?)` | Procura pontos altos e visíveis em volta do trajeto (ou avalia `candidates` explícitos com `height_m` e `name` por local) e ordena pelo salto mais fraco (A→R, R→B). Com `max_repeaters` entre 2 e 4, monta uma cadeia que maximiza o pior salto ([benchmark](docs/launch/runs/repeater-chain-benchmark.json)). |
| `coverage(point, radius_km, preset, height_m)` | Varredura radial com ITM: área por faixa de margem (ou faixas próprias com `bands_db=[20, 10, 0, -10]`), ponto alcançável mais distante, um arquivo GeoJSON (um MultiPolygon por faixa) e uma sobreposição PNG transparente opcional com legenda. 10 km em ~1 s. |
| `elevation_profile(a, b, samples)` | Perfil do terreno entre dois pontos. |
| `mesh_check(nodes, preset, find_repeaters?, plan_new?, explain?, export?)` | Todos os enlaces entre os seus nós (veredito e margem), grupos conectados, nós isolados, repetidores entre grupos e sugestão dos próximos nós (`plan_new`, `explain`) maximizando conectividade e cobertura; GeoJSON/KML/PNG opcional. Perfis de terreno vetorizados e em cache simétrico escalam para 50 / 200 / 500 nós em 0,53 s / 8,42 s / 56,03 s a frio e 0,39 s / 6,50 s / 41,57 s a quente ([benchmark](docs/launch/runs/mesh-scale-benchmark.json)). |
| `list_presets(filter?)` | Nomes de presets para o parâmetro `preset`. Sem filtro: só os nomes, agrupados por família; com filtro (substring, p. ex. `EU_868`): frequência, largura de banda, spreading factor e sensibilidade de cada resultado. |

Os pontos são `{"lat": …, "lon": …}` (WGS84). `link_check`, `suggest_repeater`, `coverage` e `mesh_check` também salvam
um mapa HTML interativo autocontido em `~/.cache/ridgehop/maps/` e retornam `html_path` (passe `html=false` para pular).

**Presets:**
- `meshtastic/<REGION>/<MODEM_PRESET>`: todas as regiões do firmware do Meshtastic (US, EU_868, ANZ, IN, BR_902, …) e
  todos os modem presets (LONG_FAST, LONG_SLOW, MEDIUM_FAST, SHORT_TURBO, …). **O Brasil usa a região `BR_902`**, por
  exemplo `meshtastic/BR_902/LONG_FAST`. A frequência é o centro da banda; a potência de TX é
  `min(limite da região, 22 dBm)`, como o firmware faz com `tx_power = 0` nos rádios SX126x.
- `lorawan/AU915/DR0`–`DR6`.
- `lorawan/EU868/DR0`–`DR6` (868,3 MHz, EIRP máxima de 16 dBm).
- `lorawan/US915/DR0`–`DR4` (uplink; DR5/DR6 são LR-FHSS e DR8–DR13 são só de descida).
- `lorawan/KR920/DR0`–`DR5` (Coreia do Sul, 14 dBm de EIRP).
- `lorawan/IN865/DR0`–`DR5` (DR7 é FSK).
- `lorawan/AS923_1/DR0`–`DR5` … `lorawan/AS923_4/DR0`–`DR5` (`AS923_N` é o grupo N do AS923 no RP002; canais padrão 923,2/923,4, 921,4/921,6, 916,6/916,8 e 917,3/917,5 MHz; EIRP máxima de 16 dBm).
- `meshcore/firmware_default`.

Cada valor cita a fonte em [`src/ridgehop/presets.yaml`](src/ridgehop/presets.yaml). A sensibilidade usa a fórmula da
Semtech com figura de ruído de 6,5 dB, que reproduz a tabela oficial de link budget do Meshtastic
([teste](tests/test_radio.py)).

Exemplo do que o agente recebe de `link_check` (resumido):

```json
{
  "verdict": "unreachable",
  "margin_db": -20.1,
  "summary": "unreachable: margin -20.1 dB (terrain blocks the line by 157 m at 8.95 km from A).",
  "line_of_sight": false,
  "main_obstruction": {"distance_km": 8.95, "terrain_m": 938.5, "above_line_m": 156.9},
  "radio": {"preset": "meshtastic/ANZ/LONG_FAST", "frequency_mhz": 921.5, "tx_power_dbm": 22, "sensitivity_dbm": -131.0}
}
```

## Teste no Glama

[![ridgehop MCP server](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop/badges/card.svg)](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop)

A [página no Glama](https://glama.ai/mcp/servers/Joaquincuevas/ridgehop) permite ver as tools, conferir a nota de
qualidade e chamá-las pelo [MCP Inspector](https://glama.ai/mcp/inspector) antes de instalar qualquer coisa.

## Configuração

[![Instalar no Cursor](https://img.shields.io/badge/Cursor-Install_MCP-000000?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=ridgehop&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJyaWRnZWhvcCJdfQ%3D%3D)
[![Instalar no VS Code](https://img.shields.io/badge/VS_Code-Install_MCP-007ACC?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=ridgehop&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22ridgehop%22%5D%7D)
[![Guia de instalação](https://img.shields.io/badge/Install_guide-8_clients-009688)](https://ridgehop.org/install/)

Para instalação em um clique no **Claude Desktop** (pacote `.mcpb`), gere `dist/ridgehop.mcpb` com
`uv run python scripts/build_mcpb.py` (a partir de `manifest.json`) e abra o arquivo. Configurações verificadas para
Claude Desktop, Claude Code, Cursor, VS Code, Cline, Zed, Gemini CLI e Codex CLI em [docs/site/install.md](docs/site/install.md).

**Claude Code**

```bash
claude mcp add ridgehop -- uvx ridgehop                             # do PyPI
claude mcp add ridgehop -- uvx --from /path/to/ridgehop ridgehop   # de um checkout, para desenvolvimento
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "ridgehop": {
      "command": "uvx",
      "args": ["ridgehop"]
    }
  }
}
```

De um checkout, use `"args": ["--from", "/path/to/ridgehop", "ridgehop"]`.

**Streamable HTTP**

Para clientes MCP que se conectam por HTTP em vez de stdio:

```bash
uvx ridgehop --transport http --port 8000       # expõe MCP em http://127.0.0.1:8000/mcp
```

Por padrão, escuta apenas em `127.0.0.1`. **O ridgehop não tem autenticação integrada**: não escute em `0.0.0.0` nem
exponha a porta diretamente na rede. Se hospedar remotamente, coloque atrás de um proxy reverso com TLS e autenticação
(as consultas podem baixar tiles de terreno para o cache).

**Docker**

```bash
docker run -i --rm -v ridgehop-cache:/tmp/ridgehop ghcr.io/joaquincuevas/ridgehop
docker run --rm -p 127.0.0.1:8000:8000 -v ridgehop-cache:/tmp/ridgehop \
  ghcr.io/joaquincuevas/ridgehop --transport http --host 0.0.0.0 --port 8000
```

Para construir localmente: `docker build -t ridgehop .`. Use `-i` sem `-t` para clientes stdio; monte um volume em
`/tmp/ridgehop` (`RIDGEHOP_CACHE`) para preservar os tiles entre reinicializações.

A primeira consulta numa área nova baixa um tile de terreno de ~40 MB (1°×1°) para `~/.cache/ridgehop` (dá para mudar
com `RIDGEHOP_CACHE`). Os arquivos GeoJSON/PNG de cobertura vão para `~/.cache/ridgehop/coverage/`.

**Uso offline em campo e gestão de cache:**

```bash
uvx ridgehop tiles fetch --around -33.45,-70.65 --radius 50   # pré-baixa tiles antes de ir a campo
uvx ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --offline   # ou RIDGEHOP_OFFLINE=1
uvx ridgehop tiles list                                      # listar tiles em cache e espaço usado
uvx ridgehop tiles clear [--older-than 30]                   # limpar cache total ou por idade
```

## No que é diferente

O ridgehop se chamava **lorascope** antes do primeiro release. Foi renomeado para não ser confundido com dois projetos
sem relação:

- **[LoRascope · Meshsight](https://github.com/fsaritome/LoRascope-Meshsight)**: um app web para planejar enlaces
  MeshCore/Meshtastic num mapa (linha de visada, Fresnel, cobertura). Bom se você quer clicar num mapa; o ridgehop não
  tem interface e é feito para ser chamado por um agente.
- **[CORIOTLAB/LoRaScope](https://github.com/CORIOTLAB/LoRaScope)**: hardware aberto para mapear cobertura LoRaWAN e
  medir a qualidade do GNSS. Ele mede a cobertura em campo; o ridgehop a prevê a partir do terreno.

| | ridgehop | [Meshtastic Site Planner](https://site.meshtastic.org) | [CloudRF](https://cloudrf.com) | [SPLAT!](https://www.qsl.net/kd2bd/splat.html) | [Radio Mobile](https://www.ve2dbe.com/english1.html) |
|---|---|---|---|---|---|
| Interface | Tools MCP para agentes de IA | App web | App web + API paga | CLI | App de desktop para Windows |
| Modelo | ITM (Longley-Rice), implementação própria validada contra o motor do Site Planner (≤ 0,01 dB) | ITM via SPLAT! | Vários (ITM, ITU, …) | ITM / ITWOM | Longley-Rice |
| Terreno | Copernicus GLO-30 (DSM de 30 m), baixado automaticamente | SRTM (AWS Terrain Tiles) | Global, alta resolução, clutter | Arquivos SRTM que você prepara | SRTM e outros |
| Busca de repetidor | ✅ ordena morros pelo salto mais fraco | Ponto mais alto perto de um local | ✅ Best Site Analysis (pago) | ❌ | Manual |
| Presets do Meshtastic | Todas as regiões e modem presets | Perfis por dispositivo | Genéricos | Manual | Manual |
| Custo / licença | Grátis, MIT | Grátis, GPL-3 | Comercial | Grátis, GPL-2 | Freeware |

O ridgehop não tenta substituir essas ferramentas. O papel dele é deixar um agente obter uma resposta conferida no meio
de uma conversa ("esse enlace é viável? qual é o melhor morro?"), em vez de chutar um alcance de memória.

## Precisão e limitações

**Validado com 16 relatos (preliminar).** O [relatório de precisão](docs/accuracy-report.md) compara cada
[relato de campo](data/field-reports) com a previsão do ridgehop: os enlaces previstos como `reachable` funcionaram 10
de 11 vezes (intervalo de 95%: 62–98%). Os 16 relatos vêm de apenas 2 sítios independentes, então os limiares padrão
não mudam até haver pelo menos 30. Um [job noturno](.github/workflows/accuracy.yml) regenera o relatório sobre terreno
real ([execução](docs/launch/runs/field-reports-accuracy.json)).

Conferido com os três recordes terra-terra da página oficial
[Range Tests](https://meshtastic.org/docs/overview/range-tests/) do Meshtastic ([detalhes](docs/accuracy.md)):

| Recorde | ridgehop vs SPLAT! (Site Planner) | Previsão do ridgehop | Realidade |
|---|---|---|---|
| 331 km, Apeninos → Snežnik | −0,05 dB | marginal, +5,7 dB | funcionou |
| 254 km, Hailstone Butte → West Butte | +0,21 dB | marginal, +4,4 dB | funcionou |
| 166 km, Karioi → Taranaki | +0,15 dB | reachable, +27,5 dB | funcionou |

- O motor ITM do ridgehop ([itmlogic](https://github.com/edwardoughton/itmlogic), em Python puro) coincide com o
  `point_to_point_ITM` do SPLAT! (o motor por trás do Meshtastic Site Planner) e com a implementação de referência da
  NTIA com diferença de até 0,01 dB em perfis reais de Santiago, e de até 0,42 dB em 60 perfis sintéticos. Método:
  [`tests/README.md`](tests/README.md); registro da decisão: [`docs/decisions.md`](docs/decisions.md).
- Essa comparação valida o modelo de propagação, não o terreno. O GLO-30 é um modelo de superfície: telhados e copas de
  árvores entram com resolução de 30 m, mas prédios individuais, perda por vegetação e interferência não são modelados.
- O limite de 10 dB para `reachable` é uma regra prática, não uma calibração
  ([#25](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- O `suggest_repeater` encadeia no máximo 4 repetidores (`max_repeaters`). Os locais que ele encontra sozinho usam
  `repeater_height_m`; passe `candidates` para dar a cada local a sua própria altura.
- O `mesh --plan` estima a área nova de cada nó sugerido numa grade grossa de 6×6 pontos: serve para ordenar locais;
  para a área real do escolhido, use `coverage`.

Trate o resultado como uma previsão e confirme com um teste de alcance.

## Desenvolvimento

```bash
uv sync
uv run pytest                     # first run downloads ~80 MB of terrain
uv run pytest -m "not network"    # offline subset
uv run ruff check . && uv run ruff format --check .
uv run python scripts/smoke_stdio.py
```

Veja o [CONTRIBUTING.md](CONTRIBUTING.md) (em inglês). Good first issues:
[link](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).

## Contribuidores

Há templates de PR para presets, casos do atlas, relatos de campo e traduções: [CONTRIBUTING.md](CONTRIBUTING.md#pr-templates).

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Joaquincuevas"><img src="https://avatars.githubusercontent.com/u/104908303?v=4&size=80" width="80px" height="80px" alt="Joaquín Cuevas"/><br /><sub><b>Joaquín Cuevas</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Documentation">📖</a> <a href="#research-Joaquincuevas" title="Research">🔬</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Joaquincuevas" title="Tests">⚠️</a> <a href="#maintenance-Joaquincuevas" title="Maintenance">🚧</a> <a href="#data-Joaquincuevas" title="Data">🔣</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/anjana-cell"><img src="https://avatars.githubusercontent.com/u/184753388?v=4&size=80" width="80px" height="80px" alt="Anjana TK"/><br /><sub><b>Anjana TK</b></sub></a><br /><a href="#infra-anjana-cell" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anjana-cell" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Aishk12"><img src="https://avatars.githubusercontent.com/u/120543985?v=4&size=80" width="80px" height="80px" alt="Aishwarya Kamble"/><br /><sub><b>Aishwarya Kamble</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Aishk12" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Aishk12" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/SHANNWD"><img src="https://avatars.githubusercontent.com/u/167665311?v=4&size=80" width="80px" height="80px" alt="SHANN"/><br /><sub><b>SHANN</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=SHANNWD" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=SHANNWD" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Dokaxz"><img src="https://avatars.githubusercontent.com/u/128160409?v=4&size=80" width="80px" height="80px" alt="Dokaxz"/><br /><sub><b>Dokaxz</b></sub></a><br /><a href="#translation-Dokaxz" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/maoji-y"><img src="https://avatars.githubusercontent.com/u/255648417?v=4&size=80" width="80px" height="80px" alt="maoji-y"/><br /><sub><b>maoji-y</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maoji-y" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maoji-y" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mir-ashiq"><img src="https://github.com/mir-ashiq.png?size=80" width="80px" height="80px" alt="Ashiq Hussain Mir"/><br /><sub><b>Ashiq Hussain Mir</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mir-ashiq" title="Code">💻</a> <a href="#data-mir-ashiq" title="Data">🔣</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mir-ashiq" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/TheNinoDev"><img src="https://github.com/TheNinoDev.png?size=80" width="80px" height="80px" alt="TheNinoDev"/><br /><sub><b>TheNinoDev</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=TheNinoDev" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/ktwu1997"><img src="https://github.com/ktwu1997.png?size=80" width="80px" height="80px" alt="ktwu1997"/><br /><sub><b>ktwu1997</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=ktwu1997" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/suirindo"><img src="https://avatars.githubusercontent.com/u/45725946?v=4&size=80" width="80px" height="80px" alt="Tomohiro Iida"/><br /><sub><b>Tomohiro Iida</b></sub></a><br /><a href="#ideas-suirindo" title="Ideas, Planning, & Feedback">🤔</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/upasanaraut07"><img src="https://avatars.githubusercontent.com/u/228177353?v=4&size=80" width="80px" height="80px" alt="upasanaraut07"/><br /><sub><b>upasanaraut07</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/issues?q=author%3Aupasanaraut07" title="Bug reports">🐛</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/sharvilshimpi27-gif"><img src="https://github.com/sharvilshimpi27-gif.png?size=80" width="80px" height="80px" alt="sharvilshimpi27-gif"/><br /><sub><b>sharvilshimpi27-gif</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=sharvilshimpi27-gif" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/flaviomartil"><img src="https://github.com/flaviomartil.png?size=80" width="80px" height="80px" alt="Flavio Martil"/><br /><sub><b>Flavio Martil</b></sub></a><br /><a href="#research-flaviomartil" title="Research">🔬</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=flaviomartil" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/aetsr"><img src="https://avatars.githubusercontent.com/u/94400509?v=4&size=80" width="80px" height="80px" alt="aetsr"/><br /><sub><b>aetsr</b></sub></a><br /><a href="#translation-aetsr" title="Translation">🌍</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aetsr" title="Documentation">📖</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/pkray2012"><img src="https://github.com/pkray2012.png?size=80" width="80px" height="80px" alt="Pradipta Ray"/><br /><sub><b>Pradipta Ray</b></sub></a><br /><a href="#translation-pkray2012" title="Translation">🌍</a></td>
          <td align="center" valign="top" width="14.28%"><a href="https://github.com/lumen482"><img src="https://github.com/lumen482.png?size=80" width="80px" height="80px" alt="lumen482"/><br /><sub><b>lumen482</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=lumen482" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=lumen482" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/priyanshiranawat15"><img src="https://github.com/priyanshiranawat15.png?size=80" width="80px" height="80px" alt="priyanshiranawat15"/><br /><sub><b>priyanshiranawat15</b></sub></a><br /><a href="#translation-priyanshiranawat15" title="Translation">🌍</a> <a href="#data-priyanshiranawat15" title="Data">🔣</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/aarithooda"><img src="https://github.com/aarithooda.png?size=80" width="80px" height="80px" alt="aarithooda"/><br /><sub><b>aarithooda</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aarithooda" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=aarithooda" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/amirplop"><img src="https://github.com/amirplop.png?size=80" width="80px" height="80px" alt="amirplop"/><br /><sub><b>amirplop</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=amirplop" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/YJuDeAd"><img src="https://github.com/YJuDeAd.png?size=80" width="80px" height="80px" alt="YJuDeAd"/><br /><sub><b>YJuDeAd</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=YJuDeAd" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=YJuDeAd" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/qiaobochi040726-source"><img src="https://github.com/qiaobochi040726-source.png?size=80" width="80px" height="80px" alt="qiaobochi040726-source"/><br /><sub><b>qiaobochi040726-source</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=qiaobochi040726-source" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=qiaobochi040726-source" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/exitliqllm"><img src="https://github.com/exitliqllm.png?size=80" width="80px" height="80px" alt="exitliqllm"/><br /><sub><b>exitliqllm</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=exitliqllm" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/atom2558"><img src="https://github.com/atom2558.png?size=80" width="80px" height="80px" alt="atom2558"/><br /><sub><b>atom2558</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=atom2558" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Kadafimuamar"><img src="https://github.com/Kadafimuamar.png?size=80" width="80px" height="80px" alt="Kadafimuamar"/><br /><sub><b>Kadafimuamar</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kadafimuamar" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mahdi-taghi"><img src="https://github.com/mahdi-taghi.png?size=80" width="80px" height="80px" alt="mahdi-taghi"/><br /><sub><b>mahdi-taghi</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mahdi-taghi" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mahdi-taghi" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/kristianalbertyn-svg"><img src="https://github.com/kristianalbertyn-svg.png?size=80" width="80px" height="80px" alt="kristianalbertyn-svg"/><br /><sub><b>kristianalbertyn-svg</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=kristianalbertyn-svg" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/gardemia-desing"><img src="https://github.com/gardemia-desing.png?size=80" width="80px" height="80px" alt="gardemia-desing"/><br /><sub><b>gardemia-desing</b></sub></a><br /><a href="#translation-gardemia-desing" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/RamiNoodle733"><img src="https://github.com/RamiNoodle733.png?size=80" width="80px" height="80px" alt="RamiNoodle733"/><br /><sub><b>RamiNoodle733</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RamiNoodle733" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/NginxL"><img src="https://github.com/NginxL.png?size=80" width="80px" height="80px" alt="NginxL"/><br /><sub><b>NginxL</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=NginxL" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/FuzzyLogic112"><img src="https://github.com/FuzzyLogic112.png?size=80" width="80px" height="80px" alt="FuzzyLogic"/><br /><sub><b>FuzzyLogic</b></sub></a><br /><a href="#translation-fuzzylogic112" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/k48561276-a11y"><img src="https://github.com/k48561276-a11y.png?size=80" width="80px" height="80px" alt="k48561276-a11y"/><br /><sub><b>k48561276-a11y</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=k48561276-a11y" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mrorobot"><img src="https://github.com/mrorobot.png?size=80" width="80px" height="80px" alt="mrorobot"/><br /><sub><b>mrorobot</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=mrorobot" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/maxlongartist"><img src="https://github.com/maxlongartist.png?size=80" width="80px" height="80px" alt="maxlongartist"/><br /><sub><b>maxlongartist</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maxlongartist" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=maxlongartist" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/zigma51"><img src="https://github.com/zigma51.png?size=80" width="80px" height="80px" alt="zigma51"/><br /><sub><b>zigma51</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=zigma51" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=zigma51" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/KangW1201"><img src="https://github.com/KangW1201.png?size=80" width="80px" height="80px" alt="KangW1201"/><br /><sub><b>KangW1201</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Documentation">📖</a> <a href="#infra-KangW1201" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=KangW1201" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/anaydev29"><img src="https://github.com/anaydev29.png?size=80" width="80px" height="80px" alt="anaydev29"/><br /><sub><b>anaydev29</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anaydev29" title="Documentation">📖</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=anaydev29" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/VENKATESH7569"><img src="https://github.com/VENKATESH7569.png?size=80" width="80px" height="80px" alt="VENKATESH7569"/><br /><sub><b>VENKATESH7569</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=VENKATESH7569" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=VENKATESH7569" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/jeremyjpj0916"><img src="https://github.com/jeremyjpj0916.png?size=80" width="80px" height="80px" alt="jeremyjpj0916"/><br /><sub><b>jeremyjpj0916</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=jeremyjpj0916" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/deepankarokade"><img src="https://github.com/deepankarokade.png?size=80" width="80px" height="80px" alt="deepankarokade"/><br /><sub><b>deepankarokade</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=deepankarokade" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=deepankarokade" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Onkar-stac"><img src="https://github.com/Onkar-stac.png?size=80" width="80px" height="80px" alt="Onkar-stac"/><br /><sub><b>Onkar-stac</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Onkar-stac" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Onkar-stac" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Amaann190"><img src="https://github.com/Amaann190.png?size=80" width="80px" height="80px" alt="Amaann190"/><br /><sub><b>Amaann190</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Amaann190" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Amaann190" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/saftman"><img src="https://github.com/saftman.png?size=80" width="80px" height="80px" alt="saftman"/><br /><sub><b>saftman</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=saftman" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=saftman" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Kartikey22196"><img src="https://github.com/Kartikey22196.png?size=80" width="80px" height="80px" alt="Kartikey22196"/><br /><sub><b>Kartikey22196</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kartikey22196" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Kartikey22196" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Prabhhx07"><img src="https://github.com/Prabhhx07.png?size=80" width="80px" height="80px" alt="Prabhhx07"/><br /><sub><b>Prabhhx07</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Prabhhx07" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Prabhhx07" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/omerdeb"><img src="https://github.com/omerdeb.png?size=80" width="80px" height="80px" alt="omerdeb"/><br /><sub><b>omerdeb</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=omerdeb" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/RohaibRazzaq"><img src="https://github.com/RohaibRazzaq.png?size=80" width="80px" height="80px" alt="RohaibRazzaq"/><br /><sub><b>RohaibRazzaq</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RohaibRazzaq" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=RohaibRazzaq" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/CODEwthJit"><img src="https://github.com/CODEwthJit.png?size=80" width="80px" height="80px" alt="CODEwthJit"/><br /><sub><b>CODEwthJit</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=CODEwthJit" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Smaran1202"><img src="https://github.com/Smaran1202.png?size=80" width="80px" height="80px" alt="Smaran1202"/><br /><sub><b>Smaran1202</b></sub></a><br /><a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Code">💻</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Tests">⚠️</a> <a href="https://github.com/Joaquincuevas/ridgehop/commits?author=Smaran1202" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/MarcoBraanco"><img src="https://github.com/MarcoBraanco.png?size=80" width="80px" height="80px" alt="MarcoBraanco"/><br /><sub><b>MarcoBraanco</b></sub></a><br /><a href="#translation-MarcoBraanco" title="Translation">🌍</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

Toda ajuda ganha uma linha: código, documentação, dados, traduções, ideias e relatos de bugs. Quer aparecer aqui?
Comece por uma [good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).

## Projetos irmãos

- [**clarent**](https://github.com/Joaquincuevas/clarent): métodos clássicos de decisão, otimização e engenharia
  (TRIZ, Kepner-Tregoe, ACH, SPC…) como ferramentas que calculam, para desenvolvedores e agentes de IA.
- [**esp32-iot-kit**](https://github.com/Joaquincuevas/esp32-iot-kit): telemetria de ESP32 + DHT22 via MQTT para
  InfluxDB e Grafana, com o servidor num único comando `docker compose`.

## Registros e diretórios

Os manifestos alinhados estão em [`server.json`](server.json) (Official MCP Registry),
[`smithery.yaml`](smithery.yaml) e [`glama.json`](glama.json), com entradas prontas para diretórios em
[`docs/registries.md`](docs/registries.md).

## Atribuição e licenças

- **ridgehop:** MIT ([LICENSE](LICENSE)).
- **Terreno:** Copernicus DEM GLO-30 (com fallback para GLO-90 onde um tile GLO-30 não é público). *© DLR e.V. 2010-2014 e © Airbus Defence and Space GmbH 2014-2018, fornecido sob
  o COPERNICUS pela União Europeia e pela ESA; todos os direitos reservados.* Lido em tempo de execução do
  [AWS Open Data](https://registry.opendata.aws/copernicus-dem/); o ridgehop não redistribui dados de terreno.
- **Modelo de propagação:** o Irregular Terrain Model (Longley-Rice) da NTIA/ITS. Em tempo de execução o ridgehop usa o
  [itmlogic](https://github.com/edwardoughton/itmlogic) (MIT). O [código de referência da NTIA](https://github.com/NTIA/itm)
  (uma obra do governo dos EUA) e o SPLAT! (GPL) são compilados só localmente por `tests/reference/` para validar os
  resultados; nenhum dos dois é distribuído.
- Os parâmetros de rádio vêm do firmware e da documentação do Meshtastic, do The Things Stack e do MeshCore, com a fonte
  citada para cada valor.

Avisos completos: [NOTICE](NOTICE).
