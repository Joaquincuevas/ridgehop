## 为 ridgehop 做贡献

[English](CONTRIBUTING.md) · [Português](CONTRIBUTING.pt-BR.md) · [हिन्दी](CONTRIBUTING.hi.md) · **简体中文**

感谢你的帮助！ridgehop 用真实地形和真实的传播模型回答“这条 LoRa 链路能通吗？如果不能，该在哪里中继？”代码、文档、翻译、预设和**实地测量**都算贡献，每一种贡献都会进入 README 的[贡献者表](README.md#contributors)。

## 10 分钟完成你的第一次贡献

从没发过 pull request？从这里开始。翻译、文档和预设类 issue 不需要安装任何东西：全部在浏览器里完成，CI 会替你跑检查。

1. **选一个 issue。** 打开 [first-timers-only 列表](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only)（只面向从未为 ridgehop 做过贡献的人），列表为空时看 [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)。**动手前先认领：** 评论 *"I'd like to take this"*，issue 就会分配给你。每人限一个 first-timers-only issue，给下一位新人留机会。

2. **在浏览器里打开文件。** 点击“Files to touch”里写的文件，再点铅笔图标（或按 `.` 打开网页编辑器）。GitHub 会替你 fork 仓库。

3. **按 issue 说明做修改。** 命令、文件名和链接保持原样。

4. **提交。** 点击 "Commit changes…"（在你的 fork 里 GitHub 可能叫 "Propose changes"），写一条简短的 [Conventional Commits](https://www.conventionalcommits.org/)（英文）信息，例如 `docs: translate CONTRIBUTING to French`。GitHub 会把它放到你 fork 的新分支上。

5. **打开 pull request。** 提交后 GitHub 会立刻给出入口。在描述里写 `Closes #N`（issue 编号）并提交。CI 会跑 Ruff 和离线测试；有失败时日志会说明原因，我们会在 PR 里帮你。

改 Python 代码或测试的 issue 用本地环境更顺手：看下一节。

## 从零到第一个 PR，15 分钟

下面的命令在一台什么都没装的机器上只要 **16 秒**（从干净 clone、空 home 目录实测；[运行日志](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt)，可用 `scripts/first_pr_walkthrough.sh` 复跑）。15 分钟里剩下的时间留给你读 issue 和做修改。首次下载约 350 MB（Python 和依赖），网速慢会多花几分钟。

| 步骤 | 做什么 | 预算 |
| --- | --- | --- |
| 1 | 选 issue 并认领 | 3 min |
| 2 | Fork、clone、`uv sync` | 2 min |
| 3 | 跑离线测试 | 1 min |
| 4 | 做修改并跑检查 | 7 min |
| 5 | Push 并打开 PR | 2 min |

1. **选一个 issue。** 浏览 [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)。每个都写了要改的文件、验收标准、提示和预估时间。**动手前先认领：** 评论 *"I'd like to take this"* 就是你的了。机器人会立刻分配，不用等维护者。

2. **准备开发环境。** 二选一：

   - **Codespaces / devcontainer（不用装任何东西）：** [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1) 容器会安装 [uv](https://docs.astral.sh/uv/)（英文）和依赖，然后跑离线测试。
   - **本地：** 在 GitHub 上 fork 仓库（或 `gh repo fork Joaquincuevas/ridgehop --clone`），然后：

     ```
     curl -LsSf https://astral.sh/uv/install.sh | sh                # skip if you already have uv
     git clone https://github.com/<you>/ridgehop && cd ridgehop     # your fork
     uv sync                                                         # also downloads Python if you need it
     ```

     可选：想在每次 commit 前跑 Ruff，安装 pre-commit hooks：

     ```
     uvx pre-commit install
     ```

3. **跑测试：一条命令。**

   ```
   uv run pytest -m "not network"   # ~6 s, no downloads
   uv run pytest                    # everything; the first run downloads ~80 MB of terrain to ~/.cache/ridgehop
   ```

4. **在分支上做修改**（`git switch -c fix/short-name`），添加或调整测试，然后跑 CI 跑的检查：

   ```
   uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"
   uv run python scripts/smoke_stdio.py   # if a tool's inputs/outputs changed: runs the real MCP server over stdio
   ```

   `uv run ruff format .` 会替你修好格式。

5. **打开 PR。** `git push -u origin fix/short-name`，然后向 `main` 打开 PR。用 [Conventional Commits](https://www.conventionalcommits.org/)（英文）（`feat:`、`fix:`、`docs:`、`test:`），描述里写 `Closes #N`。CI 会跑 ruff、Python 3.10–3.13 上的 pytest 和 stdio 冒烟测试。48 小时内会有 review。

卡住了？在 issue 里问，或去 [Discussions → Q&A](https://github.com/Joaquincuevas/ridgehop/discussions/categories/q-a)（英文）。提问也是贡献。

## 一页看懂架构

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

- **一切都是 (terrain, radio, geometry) 的纯函数。** 除了瓦片缓存没有全局状态，所以大多数功能可以用合成剖面、无网络测试（见 `tests/test_link.py` 和 `tests/test_coverage.py` 的 `flat_terrain` fixture）。
- **预设是数据。** 新增地区或调制解调器预设就是改 `presets.yaml`、注明来源，再给 `tests/test_radio.py` 加一行。
- **模型是验证过的，不是假设的。** `tests/reference/` 在本地编译 SPLAT!（Meshtastic Site Planner 引擎）和 NTIA 参考 ITM 并保存结果；`tests/test_itm.py` 和 `tests/test_accuracy.py` 让 ridgehop 与两者保持在容差内。见 [docs/accuracy.md](docs/accuracy.md)（英文）。
- **工具输出是给 agent 读的。** 保持紧凑，大数据（GeoJSON、PNG）放文件里。

| 你想… | 从这里开始 |
| --- | --- |
| 新增地区 / 调制解调器 / LoRaWAN 数据速率 | `src/ridgehop/presets.yaml`、`tests/test_radio.py` |
| 改工具的返回值或参数 | `src/ridgehop/server.py` + 它调用的模块、`scripts/smoke_stdio.py` |
| 改进中继搜索 | `src/ridgehop/repeater.py`、`tests/test_repeater.py` |
| 新增输出格式（KML、Site Planner 链接…） | `src/ridgehop/coverage.py` / `link.py` |
| 地形来源或缓存 | `src/ridgehop/terrain.py`、`tests/test_terrain.py` |
| 文档、翻译、示例 | `README*.md`、`docs/` |
| atlas 案例 / 实地报告 | `docs/atlas/cases.yaml`、`data/field-reports/` |

## 不写代码？非常欢迎

- **实地报告。** 两个节点、已知位置和天线高度、能不能通（有 SNR/RSSI 更好）。开一个[实地报告 issue](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)，或按 [docs/field-reports.md](docs/field-reports.md)（英文）加一个 JSON 文件。这是校准 ridgehop 最有价值的贡献。
- **翻译。** 已有西班牙语和巴西葡萄牙语 README；开放的[翻译 issues](https://github.com/Joaquincuevas/ridgehop/labels/translation)涵盖 CONTRIBUTING、实地报告指南和更多语言。没有你语言的 issue？用[翻译表单](https://github.com/Joaquincuevas/ridgehop/issues/new?template=translation.yml)。
- **预设核对。** 你的地区对吗？`presets.yaml` 里每个值都注明了可核查的来源。

### PR 模板

默认模板适合代码修改。下面四种（模板为英文）从 GitHub compare 页打开 PR，并在 URL 后加 `&template=<file>`，例如 `https://github.com/Joaquincuevas/ridgehop/compare/main...you:your-branch?expand=1&template=preset.md`。

| 你的 PR | 模板 | Label |
| --- | --- | --- |
| 地区或调制解调器预设 | [`preset.md`](.github/PULL_REQUEST_TEMPLATE/preset.md) | `region-preset` |
| atlas 案例 | [`atlas-case.md`](.github/PULL_REQUEST_TEMPLATE/atlas-case.md) | `atlas-case` |
| 实地报告 | [`field-report.md`](.github/PULL_REQUEST_TEMPLATE/field-report.md) | `field-data` |
| 翻译 | [`translation.md`](.github/PULL_REQUEST_TEMPLATE/translation.md) | `translation` |

## 基本规则

- **注明来源。** `presets.yaml` 里每个射频值都要写明出处。找不到来源就标 `TODO`，不要猜。
- **别破坏模型验证。** 改了 `itm.py` 就用 `uv run python tests/reference/make_reference.py` 重新生成参考（需要 git 和 C++ 编译器），并说明任何变化。
- 下载地形的测试标 `@pytest.mark.network`。
- **库代码永远不要写 stdout：** MCP 服务器用 stdio 说 JSON-RPC。日志写 stderr。
- **包里不放 GPL 代码。** SPLAT! 只由参考脚本在本地编译。
- **动手前先认领 issue。** 在空闲 issue 下评论 "I'd like to take this"（或 `/claim`），立刻分配给你。不要做没分配给你的 issue：已被人认领就换一个，或在 issue 里问。认领后 14 天无活动（无评论、无关联 PR）会被释放，别人可以接手；你可以随时重新认领。引用该 issue 的开放 PR 会保留认领。见 `scripts/claims.py`。
- **first-timers-only issue 只给首次贡献者。** 如果你已经为 ridgehop 做过贡献（合并的 PR，或[贡献者表](README.md#contributors)里的一行），请把它们留给新人，选 [good first issue](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue) 或其他 issue。认领机器人会检查已合并的 PR，如果你已有合并的 PR，就不会分配 `first-timers-only` issue。

## 认可

每份贡献都会让你通过 [all-contributors](https://allcontributors.org)（英文）在[贡献者表](README.md#contributors)（英文）里有一行：代码、文档、数据、翻译，以及塑造了某个 issue 或修复的想法和 bug 报告，哪怕没有 PR。CHANGELOG 会写明每处修改的作者，每个版本都会列出所有帮忙的人。`tests/test_contributors.py` 会检查 CHANGELOG 里提到的每个人在三份 README 里都有行。

参与即表示你同意[行为准则](CODE_OF_CONDUCT.md)（英文）。
