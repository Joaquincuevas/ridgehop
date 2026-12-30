# Relatos de campo

[English](field-reports.md) · [Español](field-reports.es.md) · **Português**

Um relato de campo é um enlace observado entre dois pontos: onde estavam as duas antenas, a que altura, com quais
configurações de rádio e se os pacotes chegaram. O ridgehop compara a previsão dele para cada relato com o que
aconteceu, então os enlaces que falharam importam tanto quanto os que funcionaram.

Cada relato é um arquivo JSON em [`data/field-reports/`](../data/field-reports/), verificado com
[`schema.json`](../data/field-reports/schema.json).

## Adicionar um relato

1. Copie um arquivo existente, por exemplo
   [`meshtastic-254km-hailstone-west-butte.json`](../data/field-reports/meshtastic-254km-hailstone-west-butte.json),
   e renomeie-o. O nome do arquivo (sem `.json`) deve ser igual ao `id`: letras minúsculas, dígitos e hifens.
2. Preencha os campos abaixo.
3. Rode `uv run python scripts/validate_reports.py` e abra um PR. O CI faz a mesma verificação em todos os arquivos.

`ridgehop evaluate data/field-reports` compara cada relato com a previsão do ridgehop (ele baixa o terreno). O
[relatório de precisão](accuracy-report.md) é a saída desse comando; um workflow noturno verifica se ele está atualizado.

Não usa git? Abra uma [issue de relato de campo](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)
e um mantenedor a transforma em arquivo.

## Importar um Range Test do Meshtastic

Para suas próprias medições de enlace direto, use um `rangetest.csv` do
[Range Test](https://meshtastic.org/docs/configuration/module/range-test/) do ESP32 por receptor, na ordem de gravação.
Informe o preset usado de fato e as alturas das antenas em metros acima do solo (`rx elevation` é a altitude, não a
altura da antena). Escolha um slug de campanha único e um diretório novo:

```bash
uv run python scripts/rangetest_to_reports.py rangetest.csv --out reports --campaign hill-test \
  --preset meshtastic/US/LONG_FAST --sender-height 3 --rx-height 1.5
uv run python scripts/validate_reports.py reports
```

Cada linha entra no primeiro enlace em que **o transmissor e o receptor** estão, cada um, a até `evaluate.SAME_SITE_M`
(500 m) das primeiras posições registradas desse enlace. Caso contrário, ela inicia um novo enlace. Posições ausentes
`(0, 0)` são ignoradas com um aviso. Cada relato conta os pacotes recebidos e traz a mediana de RSSI e SNR. Para cada nó
`from`, `seq 10` seguido de `seq 12` na mesma parada conta como três enviados. Uma mudança de enlace inicia uma nova
contagem, mesmo na volta. Sequências ausentes, repetidas ou decrescentes em uma visita deixam `packets_sent` fora desse
relato.

O log mostra apenas os sucessos. Adicione separadamente os enlaces que você sabe que falharam. Confira as coordenadas
antes de compartilhar os arquivos JSON como `own-measurement`; elas podem revelar locais privados.

## Campos

| Campo | Obrigatório | Significado |
|---|---|---|
| `id` | sim | Igual ao nome do arquivo. |
| `a`, `b` | sim | `lat`, `lon` em graus decimais, `height_m` acima do solo, `name` opcional. |
| `radio.preset` | sim | Um nome de `ridgehop presets`. Os outros campos de `radio` substituem o preset: `frequency_mhz`, `tx_power_dbm`, `antenna_gain_a_dbi`, `antenna_gain_b_dbi`, `cable_loss_db`, `sensitivity_dbm`. |
| `observed.worked` | sim | `true` se pelo menos um pacote foi decodificado pelo enlace direto, sem nenhum relay no meio. |
| `observed.*` | não | `direction` (`a_to_b`, `b_to_a`, `both`), `packets_sent`, `packets_received`, `rssi_dbm`, `snr_db`. |
| `source.url`, `source.license` | sim | De onde vêm os fatos e a licença dessa página. |
| `source.archive_url`, `source.attribution` | não | Uma cópia arquivada e a quem dar crédito. |
| `date`, `campaign`, `estimated`, `notes` | não | Veja abaixo. |

O validador também verifica que `a` e `b` são diferentes, que `packets_received ≤ packets_sent`, que `worked` concorda
com `packets_received`, que um enlace que falhou não tem RSSI nem SNR, que o preset existe, que a data não está no futuro
e que o mesmo enlace não foi relatado duas vezes (mesmos pontos, data e preset, com A→B e B→A contados como o mesmo
enlace).

## Regras

- **Somente fatos.** Coordenadas, alturas, configurações, resultado e leituras. Não copie texto, fotos nem mapas da
  fonte; `notes` é para uma linha curta com suas próprias palavras.
- **Cite a fonte e a licença de cada relato.** `source.license` é o id SPDX da licença da fonte (`CC-BY-4.0`, …),
  `not-stated` quando a página não informa nenhuma, ou `own-measurement` para os seus próprios dados, que então são
  publicados sob a licença deste repositório. `source.url` é obrigatório, a menos que os dados sejam de uma medição sua.
- **Diga o que você estimou.** Se a fonte não informa um valor (uma altura lida em uma foto, uma posição marcada em um
  mapa), liste-o em `estimated`, por exemplo `["a.height_m", "radio.tx_power_dbm"]`. Os campos que você deixar fora de
  `radio` usam o valor do preset. Um relato com posição estimada (`a.lat`, `a.lon`, `b.lat` ou `b.lon`) aparece no
  relatório de precisão, mas não conta nos números dele até a posição ser confirmada.
- **Um arquivo por enlace.** Relatos da mesma campanha ou rede compartilham um slug em `campaign`.

## Fontes no conjunto de dados

| Campanha | Relatos | Licença | Como foram escolhidos |
|---|---|---|---|
| Recorde de alcance do Meshtastic, Alberta–Montana | 1 | não informada | O recorde listado na documentação de range test do Meshtastic. As alturas são estimadas. |
| [Funchal, Madeira](https://doi.org/10.17632/79vh7wnwhg.2) (Azevedo e Mendonça, Universidade da Madeira) | 15 | CC BY 4.0 | [`scripts/import_funchal.py`](../scripts/import_funchal.py): por gateway, os locais de uplink nos percentis 10, 30, 50, 70 e 90 de distância. |

Os enlaces de Funchal usam SF12 a 125 kHz, então adotam o preset `lorawan/AU915/DR0` (mesmo spreading factor e mesma
largura de banda) com a frequência da campanha e potência de 14 dBm; o ridgehop ainda não tem um preset EU868 (#49). Os
relatos são uma amostra fixa da campanha, convertida para este formato; cada enlace de gateway conta 8 pacotes, e RSSI e
SNR são as medianas dos pacotes recebidos.
