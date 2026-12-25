# ridgehop में योगदान

[English](CONTRIBUTING.md) · **हिन्दी**

मदद के लिए धन्यवाद! ridgehop असली terrain और असली propagation model के आधार पर इस सवाल का जवाब देता है: "क्या यह
LoRa link पहुँचेगा, और अगर नहीं, तो hop कहाँ करूँ?" कोड, docs, अनुवाद, presets और **field measurements**, सब
योगदान गिने जाते हैं, और हर तरह का योगदान README की contributors table में दर्ज होता है।

## 10 मिनट में आपका पहला योगदान

कभी pull request नहीं भेजा? यहाँ से शुरू करें। अनुवाद, docs और preset वाले issues के लिए कुछ भी install नहीं करना
पड़ता: सारा काम browser में होता है, और checks CI आपके लिए चला देता है।

1. **कोई issue चुनें।**
   [first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) सूची खोलें (यह सिर्फ़ उन लोगों
   के लिए है जिन्होंने ridgehop में पहले कभी योगदान नहीं दिया है), या अगर वह सूची खाली हो तो
   [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue) देखें। **काम शुरू करने से पहले issue claim करें:** issue पर
   *"I'd like to take this"* comment करें (ये शब्द अंग्रेज़ी में ही लिखें, bot इन्हीं को पहचानता है) और issue आपको
   assign हो जाएगा। हर व्यक्ति एक ही first-timers-only issue ले, ताकि अगले नए साथी के लिए भी कुछ बचा रहे।
2. **Browser में फ़ाइल खोलें।** Issue में "Files to touch" के नीचे दी गई फ़ाइल पर click करें, फिर pencil icon पर
   (या web editor के लिए `.` दबाएँ)। GitHub आपके लिए repository को fork कर देता है।
3. **वह बदलाव करें** जो issue में बताया गया है। Commands, फ़ाइलों के नाम और links को ठीक वैसा ही रहने दें जैसे वे हैं।
4. **Commit करें।** "Commit changes…" पर click करें (आपके fork पर GitHub इसे "Propose changes" कह सकता है) और एक
   छोटा [Conventional Commits](https://www.conventionalcommits.org/) (अंग्रेज़ी में) message लिखें, जैसे
   `docs: translate CONTRIBUTING to French`। GitHub इसे आपके fork की एक नई branch पर रख देता है।
5. **Pull request खोलें।** Commit के तुरंत बाद GitHub यह विकल्प देता है। Description में `Closes #N` (issue का नंबर)
   लिखें और submit करें। CI, Ruff और offline tests चलाता है; अगर कुछ fail होता है, तो log बताता है कि क्या गड़बड़
   है, और PR में हम आपकी मदद करते हैं।

Python कोड या tests बदलने वाले issues local setup के साथ आसान रहते हैं: इसके लिए अगला section देखें।

## शून्य से पहले PR तक, 15 मिनट में

नीचे दिए गए commands, बिना कुछ install की हुई machine पर **16 सेकंड** लेते हैं। यह एक साफ़ clone और खाली home
directory से मापा गया है: [run log](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt) (अंग्रेज़ी में) देखें, या
`scripts/first_pr_walkthrough.sh` से इसे खुद दोबारा चलाएँ। 15 मिनट में से बाकी समय आपका है: issue पढ़ना और बदलाव
करना। पहली बार लगभग 350 MB download होता है (Python और dependencies), इसलिए धीमे connection पर कुछ मिनट और लग
सकते हैं।

| चरण | आप क्या करते हैं | समय |
|---|---|---|
| 1 | कोई issue चुनें और उसे claim करें | 3 मिनट |
| 2 | Fork, clone, `uv sync` | 2 मिनट |
| 3 | Offline tests चलाएँ | 1 मिनट |
| 4 | बदलाव करें और checks चलाएँ | 7 मिनट |
| 5 | Push करें और PR खोलें | 2 मिनट |

1. **कोई issue चुनें।** [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
   देखें। हर issue में बदलने वाली फ़ाइलें, acceptance criteria, एक hint और अनुमानित समय लिखा होता है।
   **काम शुरू करने से पहले issue claim करें:** *"I'd like to take this"* comment करें और issue आपका हो गया। Bot उसे
   तुरंत assign कर देता है, इसलिए किसी maintainer के जवाब का इंतज़ार करने की ज़रूरत नहीं है।
2. **Dev environment तैयार करें।** इनमें से कोई एक चुनें:
   - **Codespaces / devcontainer (कुछ भी install नहीं करना):**
     [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
     Container [uv](https://docs.astral.sh/uv/) (अंग्रेज़ी में) और dependencies install करता है, फिर offline tests
     चलाता है।
   - **Local:** GitHub पर repo को fork करें (या `gh repo fork Joaquincuevas/ridgehop --clone`), फिर
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh                # अगर uv पहले से है तो इसे छोड़ दें
     git clone https://github.com/<you>/ridgehop && cd ridgehop     # आपका fork
     uv sync                                                         # ज़रूरत हो तो Python भी download कर लेता है
     ```
     वैकल्पिक: हर commit से पहले Ruff चलाने के लिए pre-commit hooks install करें:

     ```bash
     uvx pre-commit install
     ```

3. **Tests चलाएँ: बस एक command।**
   ```bash
   uv run pytest -m "not network"   # ~6 s, कोई download नहीं
   uv run pytest                    # सब कुछ; पहली बार ~80 MB terrain ~/.cache/ridgehop में download होता है
   ```
4. **बदलाव करें** एक branch पर (`git switch -c fix/short-name`), कोई test जोड़ें या बदलें, फिर वही चलाएँ जो CI
   चलाता है:
   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"
   uv run python scripts/smoke_stdio.py   # अगर किसी tool के inputs/outputs बदले हैं: असली MCP server को stdio पर चलाता है
   ```
   `uv run ruff format .` आपके लिए formatting ठीक कर देता है।
5. **PR खोलें।** `git push -u origin fix/short-name`, फिर `main` के लिए PR खोलें।
   [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`; अंग्रेज़ी में)
   इस्तेमाल करें और description में `Closes #N` लिखें। CI, Python 3.10–3.13 पर ruff, pytest और stdio smoke test
   चलाता है। 48 घंटे के अंदर आपको review मिल जाएगा।

अटक गए? Issue में या [Discussions → Q&A](https://github.com/Joaquincuevas/ridgehop/discussions/categories/q-a) में
पूछें। सवाल पूछना भी योगदान है।

## एक पेज में architecture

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

- **हर चीज़ (terrain, radio, geometry) का एक pure function है।** Tile cache के अलावा कोई global state नहीं है,
  इसलिए ज़्यादातर features को एक synthetic profile के साथ, बिना network के test किया जा सकता है (देखें
  `tests/test_link.py` और `tests/test_coverage.py` में `flat_terrain` fixture)।
- **Presets सिर्फ़ data हैं।** कोई region या modem preset जोड़ने का मतलब है `presets.yaml` में बदलाव करना, source
  का हवाला देना, और `tests/test_radio.py` में एक line जोड़ना।
- **Model को validate किया गया है, मान नहीं लिया गया।** `tests/reference/` SPLAT! (Meshtastic Site Planner का
  engine) और NTIA के reference ITM को locally compile करता है और उनके नतीजे सहेज कर रखता है; `tests/test_itm.py`
  और `tests/test_accuracy.py` यह पक्का करते हैं कि ridgehop दोनों की tolerance के भीतर रहे। देखें
  [docs/accuracy.md](docs/accuracy.md) (अंग्रेज़ी में)।
- **Tool outputs को एक agent पढ़ता है।** उन्हें compact रखें और बड़ा data (GeoJSON, PNG) फ़ाइलों में रखें।

| आप यह करना चाहते हैं… | यहाँ से शुरू करें |
|---|---|
| region / modem / LoRaWAN data rate जोड़ना | `src/ridgehop/presets.yaml`, `tests/test_radio.py` |
| कोई tool क्या लौटाता या स्वीकार करता है, उसे बदलना | `src/ridgehop/server.py` + वह module जिसे वह call करता है, `scripts/smoke_stdio.py` |
| repeater search को बेहतर बनाना | `src/ridgehop/repeater.py`, `tests/test_repeater.py` |
| नया output format (KML, Site Planner link…) | `src/ridgehop/coverage.py` / `link.py` |
| terrain sources या caching | `src/ridgehop/terrain.py`, `tests/test_terrain.py` |
| docs, अनुवाद, examples | `README*.md`, `docs/` |
| atlas case / field report | `docs/atlas/cases.yaml`, `data/field-reports/` |

## कोडर नहीं हैं? आपका भी स्वागत है

- **Field reports।** दो nodes, उनकी ज्ञात positions और antenna heights, और क्या वे आपस में बात कर पाते हैं (अगर हो
  तो SNR/RSSI भी)। एक [field report issue](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)
  खोलें, या [docs/field-reports.md](docs/field-reports.md) (अंग्रेज़ी में) में बताए तरीके से एक JSON फ़ाइल जोड़ें।
  ridgehop को calibrate करने के लिए यह सबसे क़ीमती योगदान है।
- **अनुवाद।** स्पेनिश और ब्राज़ीलियाई पुर्तगाली में README पहले से हैं; खुले
  [translation issues](https://github.com/Joaquincuevas/ridgehop/labels/translation) में CONTRIBUTING, field report
  guide और नई भाषाओं का काम है। आपकी भाषा के लिए कोई issue नहीं है?
  [translation form](https://github.com/Joaquincuevas/ridgehop/issues/new?template=translation.yml) इस्तेमाल करें।
- **Preset checks।** क्या आपके region के मान सही हैं? `presets.yaml` की हर value किसी source का हवाला देती है, जिसे
  आप खुद जाँच सकते हैं।

### PR templates

Default template कोड बदलावों के लिए है। नीचे दिए गए चार प्रकारों के लिए (templates अंग्रेज़ी में हैं), GitHub के
compare page से PR खोलें और उसके URL में `&template=<file>` जोड़ें, जैसे
`https://github.com/Joaquincuevas/ridgehop/compare/main...you:your-branch?expand=1&template=preset.md`।

| आपका PR | Template | Label |
|---|---|---|
| कोई region या modem preset | [`preset.md`](.github/PULL_REQUEST_TEMPLATE/preset.md) | `region-preset` |
| कोई atlas case | [`atlas-case.md`](.github/PULL_REQUEST_TEMPLATE/atlas-case.md) | `atlas-case` |
| कोई field report | [`field-report.md`](.github/PULL_REQUEST_TEMPLATE/field-report.md) | `field-data` |
| कोई अनुवाद | [`translation.md`](.github/PULL_REQUEST_TEMPLATE/translation.md) | `translation` |

## बुनियादी नियम

- **अपने sources का हवाला दें।** `presets.yaml` में हर radio value बताती है कि वह कहाँ से ली गई है। अगर आपको source
  न मिले, तो अंदाज़ा लगाने के बजाय उसे `TODO` mark करें।
- **Model validation को न तोड़ें।** अगर आप `itm.py` में बदलाव करते हैं, तो
  `uv run python tests/reference/make_reference.py` से references फिर से generate करें (इसके लिए git और एक C++
  compiler चाहिए) और हर बदलाव की वजह समझाएँ।
- Terrain download करने वाले tests पर `@pytest.mark.network` mark लगा होता है।
- Library code से **कभी stdout पर न लिखें**: MCP server stdio पर JSON-RPC के ज़रिए बात करता है। Log stderr पर करें।
- **Package में कोई GPL कोड नहीं।** SPLAT! को सिर्फ़ reference script locally compile करती है।
- **किसी issue पर काम करने से पहले उसे claim करें।** किसी free issue पर "I'd like to take this" (या `/claim`)
  comment करें और वह तुरंत आपको assign हो जाएगा। जो issue आपको assign नहीं है, उस पर काम शुरू न करें: अगर किसी और ने
  उसे ले लिया है, तो कोई दूसरा issue चुनें या issue पर पूछें। जिस claim पर 14 दिन तक कोई activity न हो (न कोई comment, न कोई linked PR), उसे छोड़ दिया जाता है ताकि कोई
  और ले सके; आप उसे कभी भी फिर से claim कर सकते हैं। Issue का हवाला देने वाला खुला PR claim को बनाए रखता है। देखें
  `scripts/claims.py`।
- **first-timers-only issues सिर्फ़ पहली बार योगदान देने वालों के लिए हैं।** अगर आप ridgehop में पहले योगदान दे चुके
  हैं (कोई merged PR, या contributors table में आपकी row), तो उन्हें नए लोगों के लिए छोड़ दें और कोई good first issue
  या दूसरा issue लें। Claims bot पहले से merged PRs की जाँच करता है और अगर आपका कोई merged PR है, तो वह आपको
  `first-timers-only` issue assign नहीं करेगा।

## श्रेय

हर योगदान के लिए [all-contributors](https://allcontributors.org) (अंग्रेज़ी में) के ज़रिए
[contributors table](README.md#contributors) (अंग्रेज़ी में) में आपकी एक row बनती है: कोड, docs, data, अनुवाद, और
वे ideas और bug reports भी जिन्होंने किसी issue या fix को आकार दिया, भले ही उनके साथ कोई PR न हो। CHANGELOG हर बदलाव
के लेखक का नाम लिखता है और हर release में मदद करने वाले सभी लोगों के नाम होते हैं। `tests/test_contributors.py`
जाँचता है कि CHANGELOG में जिसका भी नाम है, उसकी तीनों READMEs में row हो।

इसमें भाग लेकर आप [Code of Conduct](CODE_OF_CONDUCT.md) (अंग्रेज़ी में) से सहमत होते हैं।
