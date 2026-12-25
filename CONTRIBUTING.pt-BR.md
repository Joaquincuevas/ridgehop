# Como contribuir com o ridgehop

[English](CONTRIBUTING.md) · **Português** · [हिन्दी](CONTRIBUTING.hi.md)

Obrigado por ajudar! O ridgehop responde "este enlace LoRa vai alcançar e, se não, onde devo colocar o repetidor?"
usando terreno real e um modelo de propagação real. Código, documentação, traduções, presets e **relatos de enlaces
reais** contam, e todo tipo de contribuição entra na tabela de contribuidores do README.

## Sua primeira contribuição em 10 minutos

Nunca enviou um pull request? Comece aqui. Issues de tradução, documentação e presets não exigem nenhuma instalação:
você faz tudo no navegador, e a CI executa as verificações para você.

1. **Escolha uma issue.** Abra a lista de
   [first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) (só para pessoas que
   nunca contribuíram com o ridgehop) ou, se a lista estiver vazia, veja as
   [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue). **Assuma a issue antes
   de começar:** comente *"I'd like to take this"* e a issue será atribuída a você. Cada pessoa pode assumir uma issue first-timers-only,
   para que ainda sobrem algumas para a próxima pessoa que chegar.
2. **Abra o arquivo no navegador.** Clique no arquivo indicado em "Files to touch" e depois no ícone de lápis (ou
   pressione `.` para abrir o editor web). O GitHub cria um fork do repositório para você.
3. **Faça a alteração** descrita na issue. Mantenha comandos, nomes de arquivos e links exatamente como estão.
4. **Faça o commit.** Clique em "Commit changes…" (no seu fork, o GitHub pode chamar essa opção de "Propose changes")
   e escreva uma mensagem curta seguindo [Conventional Commits](https://www.conventionalcommits.org/), por exemplo,
   `docs: translate CONTRIBUTING to French`. O GitHub coloca a alteração em uma nova branch do seu fork.
5. **Abra o pull request.** O GitHub oferece essa opção logo após o commit. Escreva `Closes #N` (o número da issue) na
   descrição e envie. A CI executa o Ruff e os testes offline; se algo falhar, o log informa o que aconteceu, e nós
   ajudamos você no PR.

Issues que alteram código Python ou testes ficam mais fáceis com uma configuração local: siga a próxima seção.

## Do zero ao seu primeiro PR em 15 minutos

Os comandos abaixo levam **16 segundos** em uma máquina sem nada instalado (medidos a partir de um clone limpo com o
diretório home vazio: [registro da execução](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt) (em inglês); execute
novamente com `scripts/first_pr_walkthrough.sh`). O restante dos 15 minutos é para você: ler a issue e fazer a
alteração. O primeiro download tem cerca de 350 MB (Python e as dependências), então uma conexão lenta acrescenta
alguns minutos.

| Etapa | O que você faz | Tempo previsto |
|---|---|---|
| 1 | Escolher e assumir uma issue | 3 min |
| 2 | Fazer fork, clonar e executar `uv sync` | 2 min |
| 3 | Executar os testes offline | 1 min |
| 4 | Fazer a alteração e executar as verificações | 7 min |
| 5 | Fazer push e abrir o PR | 2 min |

1. **Escolha uma issue.** Veja as [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).
   Cada uma informa os arquivos a alterar, os critérios de aceite, uma dica e o tempo estimado. **Assuma a issue antes
   de começar:** comente *"I'd like to take this"* e ela será sua. Um bot faz a atribuição na hora, então não é
   necessário esperar uma pessoa responder.
2. **Prepare um ambiente de desenvolvimento.** Escolha uma opção:
   - **Codespaces / devcontainer (nada para instalar):**
     [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
     O contêiner instala o [uv](https://docs.astral.sh/uv/) (em inglês) e as dependências, depois executa os testes
     offline.
   - **Local:** faça um fork do repositório no GitHub (ou use `gh repo fork Joaquincuevas/ridgehop --clone`) e depois
     execute:
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh                # skip if you already have uv
     git clone https://github.com/<you>/ridgehop && cd ridgehop     # your fork
     uv sync                                                         # also downloads Python if you need it
     ```
     Opcional: para executar o Ruff antes de cada commit, instale os hooks de pre-commit:

     ```bash
     uvx pre-commit install
     ```

3. **Execute os testes: um comando.**
   ```bash
   uv run pytest -m "not network"   # ~6 s, no downloads
   uv run pytest                    # everything; the first run downloads ~80 MB of terrain to ~/.cache/ridgehop
   ```
4. **Faça a alteração** em uma branch (`git switch -c fix/short-name`), adicione ou ajuste um teste e execute o que a
   CI executa:
   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"
   uv run python scripts/smoke_stdio.py   # if a tool's inputs/outputs changed: runs the real MCP server over stdio
   ```
   `uv run ruff format .` corrige a formatação para você.
5. **Abra o PR.** Use `git push -u origin fix/short-name` e abra o PR para a branch `main`. Siga
   [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`) e escreva
   `Closes #N` na descrição. A CI executa ruff, pytest no Python 3.10–3.13 e o teste de fumaça por stdio. Você receberá
   uma revisão em até 48 horas.

Encontrou algum problema? Pergunte na issue ou em
[Discussions → Q&A](https://github.com/Joaquincuevas/ridgehop/discussions/categories/q-a). Perguntas também são
contribuições.

## Arquitetura em uma página

```
MCP client (Claude, Cursor, …)
        │ JSON-RPC over stdio
        ▼
cli.py ──── subcommands (check, repeater, coverage, profile, presets, mesh); no command → MCP server
server.py ── 6 tools: elevation_profile · link_check · suggest_repeater · coverage · mesh_check · list_presets
   │           (pydantic-validated inputs; ValueError → readable ToolError)
   ├── link.py       link_check(): profile → ITM loss → margin → verdict; geometry(): line of sight + Fresnel
   ├── repeater.py   suggest_repeater(): grid of high points around A–B, 1 repeater or a chain (widest-path search)
   ├── coverage.py   coverage(): radial ITM sweep → margin grid → GeoJSON bands + optional PNG (stdlib zlib)
   ├── mesh.py       mesh_check(): every pair of nodes → groups (union-find) → repeaters between groups
   └── export.py     KML and Meshtastic Site Planner links
            │
            ├── radio.py + presets.yaml   preset name + overrides → frequency, TX power, gains, sensitivity
            ├── terrain.py                Copernicus GLO-30 tiles from AWS (cached in ~/.cache/ridgehop), bilinear
            │                             sampling, great-circle profiles
            └── itm.py                    Longley-Rice / ITM point-to-point (itmlogic), with SPLAT!'s conventions
```

- **Tudo é uma função pura de (terreno, rádio, geometria).** Não há estado global além do cache de tiles, então a
  maioria das funcionalidades pode ser testada com um perfil sintético e sem rede (veja `tests/test_link.py` e a
  fixture `flat_terrain` em `tests/test_coverage.py`).
- **Presets são dados.** Adicionar uma região ou um preset de modem significa editar `presets.yaml`, citar a fonte e
  adicionar uma linha a `tests/test_radio.py`.
- **O modelo é validado, não presumido.** `tests/reference/` compila localmente o SPLAT! (o motor do Meshtastic Site
  Planner) e o ITM de referência da NTIA e armazena os resultados; `tests/test_itm.py` e `tests/test_accuracy.py`
  mantêm o ridgehop dentro da tolerância de ambos. Veja [docs/accuracy.md](docs/accuracy.md) (em inglês).
- **As saídas das tools são lidas por um agente.** Mantenha-as compactas e coloque dados grandes (GeoJSON, PNG) em
  arquivos.

| Você quer… | Comece em |
|---|---|
| adicionar uma região / preset de modem / taxa de dados LoRaWAN | `src/ridgehop/presets.yaml`, `tests/test_radio.py` |
| alterar o que uma tool retorna ou aceita | `src/ridgehop/server.py` + o módulo que ela chama, `scripts/smoke_stdio.py` |
| melhorar a busca de repetidores | `src/ridgehop/repeater.py`, `tests/test_repeater.py` |
| adicionar um formato de saída (KML, link do Site Planner…) | `src/ridgehop/coverage.py` / `link.py` |
| alterar fontes de terreno ou cache | `src/ridgehop/terrain.py`, `tests/test_terrain.py` |
| trabalhar em documentação, traduções ou exemplos | `README*.md`, `docs/` |
| adicionar um caso do atlas / relato de campo | `docs/atlas/cases.yaml`, `data/field-reports/` |

## Não programa? Você é muito bem-vindo

- **Relatos de campo.** Dois nós, posições e alturas das antenas conhecidas e se eles se comunicam (SNR/RSSI, se você
  tiver). Abra uma [issue de relato de campo](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)
  ou adicione um arquivo JSON conforme descrito em [docs/field-reports.md](docs/field-reports.md) (em inglês). Essa é a
  contribuição mais valiosa para calibrar o ridgehop.
- **Traduções.** Já existem READMEs em espanhol e português brasileiro; as
  [issues de tradução](https://github.com/Joaquincuevas/ridgehop/labels/translation) abertas abrangem o CONTRIBUTING,
  o guia de relatos de campo e mais idiomas. Não há uma issue para o seu idioma? Use o
  [formulário de tradução](https://github.com/Joaquincuevas/ridgehop/issues/new?template=translation.yml).
- **Verificações de presets.** A sua região está correta? Cada valor em `presets.yaml` cita uma fonte que você pode
  verificar.

### Templates de PR

O template padrão serve para alterações de código. Para os quatro tipos abaixo (os templates estão em inglês), abra o
PR pela página de comparação do GitHub e acrescente `&template=<file>` à URL, por exemplo:
`https://github.com/Joaquincuevas/ridgehop/compare/main...you:your-branch?expand=1&template=preset.md`.

| Seu PR | Template | Label |
|---|---|---|
| uma região ou um preset de modem | [`preset.md`](.github/PULL_REQUEST_TEMPLATE/preset.md) | `region-preset` |
| um caso do atlas | [`atlas-case.md`](.github/PULL_REQUEST_TEMPLATE/atlas-case.md) | `atlas-case` |
| um relato de campo | [`field-report.md`](.github/PULL_REQUEST_TEMPLATE/field-report.md) | `field-data` |
| uma tradução | [`translation.md`](.github/PULL_REQUEST_TEMPLATE/translation.md) | `translation` |

## Regras básicas

- **Cite suas fontes.** Cada valor de rádio em `presets.yaml` informa de onde veio. Se você não encontrar uma fonte,
  marque-o como `TODO` em vez de adivinhar.
- **Não quebre a validação do modelo.** Se alterar `itm.py`, regenere as referências com
  `uv run python tests/reference/make_reference.py` (requer git e um compilador C++) e explique qualquer alteração.
- Os testes que baixam terreno são marcados com `@pytest.mark.network`.
- **Nunca escreva em stdout** a partir do código da biblioteca: o servidor MCP se comunica por JSON-RPC sobre stdio.
  Registre logs em stderr.
- **Nenhum código GPL no pacote.** O SPLAT! só é compilado localmente pelo script de referência.
- **Assuma a issue antes de trabalhar nela.** Comente "I'd like to take this" (ou `/claim`) em uma issue livre e ela
  será atribuída imediatamente a você. Não comece uma issue que não esteja atribuída a você: se alguém já a assumiu,
  escolha outra ou pergunte na issue. Uma atribuição sem atividade por 14 dias (sem comentários nem PR vinculado) é liberada para que outra pessoa
  possa assumi-la; você pode assumi-la novamente a qualquer momento. Um PR aberto que menciona a issue mantém a
  atribuição. Veja `scripts/claims.py`.
- **Issues first-timers-only são só para quem contribui pela primeira vez.** Se você já contribuiu com o ridgehop (um
  PR aceito ou uma linha na tabela de contribuidores), deixe-as para quem está chegando e escolha uma good first issue
  ou qualquer outra issue. O bot de atribuição verifica PRs aceitos e não atribui uma issue `first-timers-only` se você
  já tiver um.

## Reconhecimento

Cada contribuição dá a você uma linha na [tabela de contribuidores](README.md#contributors) (em inglês) por meio do
[all-contributors](https://allcontributors.org) (em inglês): código, documentação, dados, traduções e também ideias e
relatos de bugs que ajudaram a moldar uma issue ou correção, mesmo sem um PR. O CHANGELOG informa o autor de cada
alteração e cada lançamento lista todas as pessoas que ajudaram. `tests/test_contributors.py` verifica se todas as
pessoas mencionadas no CHANGELOG têm uma linha nos três READMEs.

Ao participar, você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md) (em inglês).
