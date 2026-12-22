# Data sources for better predictions: terrain, clutter, basemaps and measured links

Research notes, checked 2026-12-22. They compare data sources that could improve ridgehop's predictions or maps,
and say which ones are worth building on. Nothing here changes ridgehop's model or defaults. Each row links to the
official page or paper it comes from; anything that could not be confirmed from a primary source is marked
**not verified**. Licences are summarised for planning only and are not legal advice.

Browser access ("CORS") was checked by requesting one file with an `Origin:` header and reading
`Access-Control-Allow-Origin` in the reply, for example:

```sh
curl -s -o /dev/null -D - -r 0-15 -H "Origin: https://joaquincuevas.github.io" URL
```

## Summary

- **Keep Copernicus GLO-30 as the default terrain.** It is the open global 30 m model with the best published
  accuracy, and its licence allows redistribution and modification with a notice ([terrain](#terrain-and-elevation)).
- **GLO-30 has holes ridgehop treats as sea.** Some land tiles are not in the public GLO-30 release (Armenia and
  Azerbaijan among them). The bucket answers 404 for them and ridgehop then uses 0 m. GLO-90 has those tiles.
- **Mapterhorn could close the gap between the web map and the CLI.** It serves Copernicus GLO-30 worldwide, plus
  1 m lidar terrain in several countries, as browser-readable tiles. The web map now uses SRTM-based AWS Terrain
  Tiles because the GLO-30 bucket sends no CORS headers ([D7](../decisions.md)).
- **FABDEM is not usable as a default:** its data licence is CC BY-NC-SA 4.0 (non-commercial).
- **Clutter is the largest modelling gap, not terrain resolution.** ITU-R P.2108-2 (11/2026) has a terminal
  clutter correction for 30 MHz–3 GHz, which covers 433, 868 and 915 MHz. Canopy-height maps (ETH 10 m,
  Meta/WRI about 1 m, both CC BY 4.0) could replace the fixed 15 m canopy height in the current experimental model.
- **Measured data is the bottleneck for calibration.** Several CC BY 4.0 LoRa datasets exist; one (Sálvora, Spain)
  publishes gateway coordinates and is the most direct next import. TTN Mapper data is PDDL 1.0 but has no documented
  export API. Meshtastic public MQTT positions are deliberately coarse and have no stated data licence.
- **Basemaps:** OpenStreetMap tiles are fine for light use if the tile policy is followed. OpenTopoMap and a
  hillshade computed from the terrain tiles add terrain context. Satellite layers carry licence limits: Esri needs
  its own terms, and recent Sentinel-2 cloudless years are non-commercial.

## Terrain and elevation

ridgehop samples GLO-30 Cloud Optimized GeoTIFFs from AWS Open Data (`src/ridgehop/terrain.py`, decision D2) and
treats a 403/404 tile as ocean. The web map in [#312](https://github.com/Joaquincuevas/ridgehop/pull/312) reads AWS
Terrain Tiles instead (decision D7). [`docs/accuracy.md`](../accuracy.md) already compares GLO-30 against SRTM on
the Meshtastic record links.

| Source | Type | Coverage | Grid | Published vertical accuracy | Licence | Use in an MIT project | Access | CORS | Cost / limits | Format |
|---|---|---|---|---|---|---|---|---|---|---|
| [Copernicus GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) | DSM (TanDEM-X, 2011–2015) | Global, minus non-released tiles | 1″ (~30 m) | < 4 m absolute (LE90), < 2 m relative on slopes ≤ 20% | [COP-DEM-GLO-30-F licence](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf): free, reproduce, distribute and adapt with notice | Yes, with the notice ridgehop already shows | [AWS bucket](https://registry.opendata.aws/copernicus-dem/) `copernicus-dem-30m` | No | Free, no key | COG, EGM2008 heights |
| [Copernicus GLO-90](https://registry.opendata.aws/copernicus-dem/) | DSM | Global, including tiles missing from GLO-30 Public | 3″ (~90 m) | Same programme as GLO-30 | COP-DEM-GLO-90-F, same terms | Yes | `copernicus-dem-90m` | No | Free | COG |
| [SRTM GL1 v3](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003) | DSM-like (C-band, Feb 2000) | 60°N–56°S | 1″ | Not verified from a primary source here | [NASA Earthdata data use policy](https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-use-guidance) | Yes, with citation | LP DAAC download (login not verified) | Not checked | Free | HGT |
| [NASADEM](https://doi.org/10.5067/MEaSUREs/NASADEM/NASADEM_HGT.001) | Reprocessed SRTM | 60°N–56°S | 1″ | Not verified here | NASA Earthdata policy | Yes, with citation | LP DAAC, [Planetary Computer](https://planetarycomputer.microsoft.com/dataset/nasadem) | Not checked | Free | HGT, COG |
| [ALOS AW3D30](https://www.eorc.jaxa.jp/ALOS/en/aw3d30/index.htm) | DSM (PRISM, 2006–2011) | Global land | 1″ | Not verified here | [JAXA terms](https://earth.jaxa.jp/policy/en.html): credit required; commercial use free with advance notice to JAXA | Usable, but the notice duty passes to users | JAXA portal, OpenTopography | Not checked | Free | GeoTIFF |
| [FABDEM](https://doi.org/10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn) | GLO-30 with buildings and forests removed ([paper](https://doi.org/10.1088/1748-9326/ac4d4f)) | 60°S–80°N | 1″ | See paper | [CC BY-NC-SA 4.0](https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/license.txt) | **No** as a default: non-commercial and share-alike | Bristol data portal | Not checked | Free | GeoTIFF |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) | DTM (bare earth) and lidar points | United States | 1 m in part, 1/3″ seamless | Per product | [Public domain](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits) | Yes | [The National Map](https://apps.nationalmap.gov/downloader/), [AWS lidar EPT](https://registry.opendata.aws/usgs-lidar/) | Yes (`prd-tnm` bucket sent `*`) | Free | COG, EPT |
| [IGN RGE ALTI](https://www.data.gouv.fr/datasets/rge-alti-r) | DTM | France | 1 m and 5 m | Per survey | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | Yes, with attribution | IGN download services | Not checked | Free | ASC, GeoTIFF |
| [UK EA LIDAR Composite DTM](https://www.data.gov.uk/dataset/01b3ee39-da3f-47b6-83da-dc98e73a461f/lidar-composite-digital-terrain-model-dtm-1m) | DTM | ~99% of England | 1, 2 and 10 m | ±15 cm RMSE per survey | [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | Yes, with attribution | Download, WCS | Not checked | Free | GeoTIFF 5 km tiles |
| Chile (national DEM/lidar) | — | — | — | — | — | — | No open national product found on [datos.gob.cl](https://datos.gob.cl) | — | — | — |
| [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) | Mosaic: SRTM, 3DEP, ETOPO1, GMTED and others ([sources](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md)) | Global | Varies, ~30 m in most land areas | Per source | Per source, [attribution list](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | Yes, with the list | XYZ tiles | Yes (`*`) | Free | Terrarium PNG 256 px |
| [Mapterhorn](https://mapterhorn.com) | Mosaic: GLO-30 worldwide plus 151 sources incl. 3DEP 1 m, RGE ALTI 1 m, LiDAR HD, EA 1 m ([list](https://download.mapterhorn.com/attribution.json)) | Global | 30 m, down to ≤ 1 m where available | Per source | Per source; the project says commercial use is intended | Yes, with the per-source attribution | [TileJSON](https://tiles.mapterhorn.com/tilejson.json), PMTiles download | Yes (`*`) | Free; "no rate limiting" stated, bulk users should self-host PMTiles | Terrarium WebP 512 px |
| [OpenTopography API](https://portal.opentopography.org/apidocs/) | Proxy for many DEMs | Global | Varies | Per source | Per source | — | REST with API key | Not checked | Free key limited per day; commercial use needs an enterprise key | GeoTIFF |

**Non-released GLO-30 tiles.** These requests returned 404 from `copernicus-dem-30m` and 206 (data) from
`copernicus-dem-90m`: `N40_00_E044_00` (Yerevan, Armenia), `N39_00_E045_00` (Armenia) and `N40_00_E049_00`
(Baku, Azerbaijan). ridgehop caches a `.missing` marker for each and returns 0 m elevation, so a land link there is
computed over a flat sea. The [Copernicus DEM page](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
lists the tiles that are not public.

**DSM or DTM.** GLO-30, SRTM and AW3D30 are surface models: tree tops and roofs are part of the "terrain". For ITM
this makes a forest act like a ridge, which is often right for a canopy over the path and wrong for an antenna in a
clearing. National lidar products (3DEP, RGE ALTI, EA) are usually bare-earth DTMs, and the high-resolution parts of
Mapterhorn are DTMs too. Swapping a DSM for a DTM removes trees and buildings, so it must come with a clutter
model, and ridgehop's results should say which surface type was used. [#299](https://github.com/Joaquincuevas/ridgehop/issues/299)
(local DEM file) should record that choice. Which surface gives better margins on real links is a measurement
question for the field reports, not something to assume.

## Land cover and clutter

The current clutter option (decision D6, `src/ridgehop/clutter.py`) reads ESA WorldCover and applies vegetation and
building losses inspired by ITU-R P.833 and P.2108. It is off by default, and canopy and building heights are fixed
at 15 m and 12 m.

| Source | What | Coverage / years | Grid | Published accuracy | Licence | Use in an MIT project | Access | CORS | Format |
|---|---|---|---|---|---|---|---|---|---|
| [ESA WorldCover v200](https://esa-worldcover.org/en) | 11 land-cover classes | Global, 2020 and 2021 | 10 m | 76.7% overall (2021) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Yes, with attribution | [AWS bucket](https://registry.opendata.aws/esa-worldcover-vito/) | No | COG |
| [Dynamic World](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) | 9 classes with per-class probabilities | Global, 2015-06-27 to now | 10 m | See catalog | CC BY 4.0 | Yes, but access needs Earth Engine | Earth Engine | n/a | Image collection |
| [Impact Observatory annual LULC](https://planetarycomputer.microsoft.com/dataset/io-lulc-annual-v02) | 9 classes | Global, 2017–2023 | 10 m | See dataset page | CC BY 4.0 | Yes | Planetary Computer | Not checked | COG |
| [Copernicus Global Land Cover](https://land.copernicus.eu/en/products/global-dynamic-land-cover) | Discrete classes and cover fractions | Global, 2015–2019 (100 m); newer 10 m product 2020 onward | 100 m / 10 m | ~80% at level 1 (100 m) | [Copernicus free and open policy](https://land.copernicus.eu/en/data-policy) | Yes, with attribution | Copernicus Land portal | Not checked | GeoTIFF |
| [ETH Global Canopy Height 2020](https://langnico.github.io/globalcanopyheight/) ([paper](https://doi.org/10.1038/s41559-023-02206-6)) | Canopy top height | Global, 2020 | 10 m | See paper | CC BY 4.0 | Yes, with attribution | Tile download, Earth Engine | Not checked | GeoTIFF |
| [Meta/WRI canopy height](https://registry.opendata.aws/dataforgood-fb-forests/) | Canopy height from Maxar imagery | Global | ~1 m | See dataset paper | CC BY 4.0 | Yes, with attribution | AWS bucket | No | COG |
| [OpenStreetMap buildings](https://wiki.openstreetmap.org/wiki/Key:building) | Footprints, sometimes `height`/`building:levels` | Global, uneven | Vector | Volunteer data | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/) | Yes for derived results ([produced work](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline)); a derived database stays ODbL | Overpass, extracts | n/a | Vector |
| [Microsoft GlobalMLBuildingFootprints](https://github.com/microsoft/GlobalMLBuildingFootprints) | ~1.4 billion footprints, heights for a subset | Global (Chile included in a release) | Vector | See README | CDLA Permissive 2.0 per README; Planetary Computer lists ODbL 1.0 | Yes | Per-quadkey downloads | n/a | GeoJSONL |
| [Google Open Buildings v3](https://sites.research.google/gr/open-buildings/) | ~1.8 billion footprints with confidence | Africa, South and Southeast Asia, Latin America, Caribbean | Vector | See site | CC BY 4.0 or ODbL, user's choice | Yes under CC BY 4.0 | CSV per S2 cell | n/a | CSV |
| [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/) | Building presence and height per year | Same regions, 2016–2023 | ~4 m effective | 1.5 m mean absolute height error, evaluated only in North America, Europe and Japan | CC BY 4.0 or ODbL | Yes under CC BY 4.0 | Earth Engine | n/a | Raster |

How other tools handle clutter:

| Tool | Clutter approach | Source |
|---|---|---|
| SPLAT! | `-gc` raises all terrain by one clutter height, except at sea level and at the two antennas | [SPLAT! manual](https://www.qsl.net/kd2bd/splat.pdf) |
| Signal-Server | Adds user-defined clutter layers (`-udt`) to the SPLAT! lineage | [README](https://github.com/Cloud-RF/Signal-Server) |
| Meshtastic Site Planner | SPLAT! ITM in WebAssembly on SRTM from AWS Terrain Tiles; models terrain only, no trees or buildings | [README](https://github.com/meshtastic/meshtastic-site-planner) |
| CloudRF | ESA WorldCover land cover with editable height and attenuation per class, user-drawn obstacles (KML/GeoJSON), lidar DSM where available | [Clutter docs](https://cloudrf.com/documentation/09-reference-data.html#clutter-data) |
| Radio Mobile | Has land-cover settings; not verified from a primary source here | — |

ITU-R recommendations (equations can be implemented; the PDFs are ITU copyright and must not be copied):

| Recommendation | Scope | Relevance |
|---|---|---|
| [P.833-10](https://www.itu.int/rec/R-REC-P.833/en) (09/2021) | Attenuation in vegetation, 30 MHz–100 GHz | Basis for the current canopy term |
| [P.2108-2](https://www.itu.int/rec/R-REC-P.2108/en) (11/2026) | Clutter loss; §3.1 height-gain terminal correction for 30 MHz–3 GHz uses clutter type and representative height | Direct fit for a terminal inside trees or buildings at 433–915 MHz |
| [P.1812-8](https://www.itu.int/rec/R-REC-P.1812/en) (09/2025) | Path-specific point-to-area prediction, 30 MHz–6 GHz | An alternative to ITM; not proposed here |

## Basemaps

`src/ridgehop/viewer.py` defaults to OpenStreetMap tiles and lets users choose others with `RIDGEHOP_TILES`. The
saved HTML maps are often opened from disk (`file://`), where the browser sends no `Referer`.

| Basemap | Licence / terms | Attribution | Heavy or commercial use | CORS |
|---|---|---|---|---|
| [OpenStreetMap standard](https://operations.osmfoundation.org/policies/tiles/) | Data ODbL; tiles under the tile usage policy | "© OpenStreetMap contributors", visible | No bulk download or prefetch; valid `User-Agent`, and `Referer` from web pages; cache ≥ 7 days; no SLA, heavy users may be blocked | Yes |
| [OpenTopoMap](https://opentopomap.org/about) | Map CC BY-SA, built from OSM and SRTM | OSM, SRTM, OpenTopoMap | Commercial use allowed with attribution and share-alike; small server, no uptime promise, no mass download | Yes |
| [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9) | Esri Master License Agreement and terms of use | Esri, Vantor, Earthstar Geographics, GIS User Community | Not for offline export (separate export layer) | Yes |
| [Sentinel-2 cloudless (EOX)](https://s2maps.eu) | 2017 layer CC BY 4.0; 2021, 2023 and 2025 layers CC BY-NC-SA 4.0 ([capabilities](https://tiles.maps.eox.at/wmts/1.0.0/WMTSCapabilities.xml)) | "Sentinel-2 cloudless by EOX" plus Copernicus | Recent years non-commercial | Yes |
| Hillshade from terrain tiles | Same as the terrain source | Terrain source | Computed in the browser, no extra server | n/a |

## Measured links for calibration

ridgehop's field reports (`data/field-reports/`) need both ends' coordinates and heights above ground, the radio
settings, and the outcome. A source is usable only if its licence lets us redistribute those facts.

| Source | What | Licence | Fits the field report format | Notes |
|---|---|---|---|---|
| Meshtastic Range Test CSV | One node's received packets with positions | Contributor's own data | Yes, via `scripts/rangetest_to_reports.py` | Already supported |
| [Funchal LoRaWAN campaign](https://doi.org/10.17632/79vh7wnwhg.2) | Round-trip samples, Madeira | CC BY 4.0 | Yes, 15 reports imported | Already in the dataset |
| [Sálvora Archipelago, Spain](https://zenodo.org/records/13835721) | Moving devices with GPS, RSSI and SNR at 3 gateways | CC BY 4.0 | Yes: gateway latitude, longitude and altitude are in the description | Gateway altitude is above sea level, so height above ground must be derived; radio settings beyond SF are not stated |
| [Antwerp LoRaWAN](https://zenodo.org/records/1193563) | 123,529 messages with GPS and RSSI per gateway | CC BY 4.0 | Not verified: gateway locations not confirmed | Built for fingerprint localisation |
| [Kawah Putih volcano](https://zenodo.org/records/23053017) | Processed LoRa telemetry, three campaigns | CC BY 4.0 | Not verified | Geometry and heights to check |
| [LoRa and LR-FHSS outdoor PDR](https://zenodo.org/records/17201713) | Packet delivery ratio and RSSI | CC BY 4.0 | Not verified | Packet counts would suit [#249](https://github.com/Joaquincuevas/ridgehop/issues/249) |
| [Urban LoRa SNR/RSSI](https://zenodo.org/records/10380403) | Urban network measurements | GPL-2.0-or-later | No: licence conflicts with the project's rules | Excluded |
| [TTN Mapper](https://docs.ttnmapper.org/FAQ.html) | Crowd-sourced LoRaWAN coverage | PDDL 1.0 | Partly: device 0.5–2 m above ground; gateway heights not documented | No documented export API |
| [Meshtastic public MQTT](https://meshtastic.org/docs/software/integrations/mqtt/) | Node positions and neighbour SNR | No data licence stated | No | Public server limits position precision; privacy and consent issues |

## Other sources

- **GNSS altitude datum.** Meshtastic positions carry both mean-sea-level `altitude` and `altitude_hae`
  ([mesh.proto](https://github.com/meshtastic/protobufs/blob/master/meshtastic/mesh.proto)). ridgehop terrain is in
  EGM2008 heights. Any importer that turns GPS altitude into height above ground must use the sea-level value (or
  HAE minus the geoid separation), never HAE directly. This also applies to the Sálvora gateway altitudes.
- **Surface refractivity** ([ITU-R P.453](https://www.itu.int/rec/R-REC-P.453/en)) gives local N0 maps; ridgehop
  uses one fixed value. The licence of the digital maps is an open question.
- **Ground conductivity** ([ITU-R P.832](https://www.itu.int/rec/R-REC-P.832/en)) and ITM climate zones are already
  tracked in [#303](https://github.com/Joaquincuevas/ridgehop/issues/303).

## Priority list

Ranked by expected effect on prediction accuracy or usefulness against effort. The ranking is a judgement based on
the tables above; none of it is measured yet.

| # | Change | Impact | Effort | Why |
|---|---|---|---|---|
| 1 | Fall back to GLO-90 where GLO-30 has no public tile | High where it applies | Low | Today those links are computed over a flat sea |
| 2 | Mapterhorn terrain in the web map, re-measured on the Link Atlas cases | High | Medium | Same base model as the CLI; 1 m lidar where available |
| 3 | P.2108-2 terminal clutter correction as an opt-in model | High | High | Standard method for 30 MHz–3 GHz terminals in clutter |
| 4 | Canopy height at the endpoints instead of a fixed 15 m | Medium | Medium | Removes an assumption from the experimental model |
| 5 | Import the Sálvora dataset | Medium | Medium | Adds a new independent site with measured SNR |
| 6 | Accuracy broken down by land cover at the endpoints | Medium | Medium | Shows where clutter matters, using data already in the repo |
| 7 | OpenTopoMap and hillshade in the web map | Medium | Low | Terrain context without a new licence burden |
| 8 | Basemap error message and tile-policy docs | Low | Low | `file://` maps send no `Referer` |
| 9 | Data sources, attribution and DSM/DTM docs | Low | Low | Users and contributors know what they are using |

Later, after more field reports: building heights at the endpoints (Microsoft or Open Buildings), local
refractivity, and comparing DSM against DTM plus clutter on measured links.

## Risks

- **Licensing.** Licences differ per dataset and per year (FABDEM and recent Sentinel-2 cloudless are
  non-commercial; OpenTopoMap is share-alike; ODbL applies to derived databases). Every new layer needs its own
  attribution in the CLI output and the maps.
- **CORS.** The GLO-30, GLO-90, WorldCover and Meta canopy buckets send no CORS headers, so the browser can't read
  them directly. Mapterhorn and AWS Terrain Tiles can be read, but they are third-party services.
- **Size.** Lidar tiles and canopy maps are large. Sampling COGs by range request or reading PMTiles keeps downloads
  small; whole-tile caching (as for GLO-30 today) would not scale to 1 m data.
- **Maintenance.** Mapterhorn and OpenTopoMap are community projects without an SLA. Dataset URLs and versions
  change; Earth Engine-only sources tie features to a Google account.
- **Accuracy claims.** A higher-resolution or newer source is not automatically more accurate for radio links.
  Every switch must be checked against the field reports before it becomes a default.

## Open questions

1. Is there an open national DEM or lidar product for Chile with a clear licence? None was found on datos.gob.cl.
2. Does TTN Mapper offer a bulk export or API for its PDDL data, and does it record gateway antenna heights?
3. Are Antwerp gateway coordinates published with the dataset?
4. Microsoft's README says CDLA Permissive 2.0, while Planetary Computer lists ODbL 1.0. Which licence applies to each release?
5. Can ITU-R P.453 digital refractivity maps be redistributed, or must they be downloaded by the user?
6. Should a mixed DSM/DTM mosaic (Mapterhorn) ever feed the CLI, or only the web map?
7. Does the OpenStreetMap tile server accept requests from `file://` pages without a `Referer`, and for how long?
8. What does Radio Mobile actually do with land cover? Its documentation could not be checked.
9. Which radio settings were used in the Sálvora, Kawah Putih and LR-FHSS campaigns?

## Sources

- Copernicus DEM: [product page](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM),
  [licence](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf),
  [AWS registry](https://registry.opendata.aws/copernicus-dem/)
- SRTM GL1 v3: [DOI](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003); NASADEM: [DOI](https://doi.org/10.5067/MEaSUREs/NASADEM/NASADEM_HGT.001);
  [NASA data use guidance](https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-use-guidance)
- ALOS AW3D30: [product](https://www.eorc.jaxa.jp/ALOS/en/aw3d30/index.htm), [JAXA policy](https://earth.jaxa.jp/policy/en.html)
- FABDEM: [data](https://doi.org/10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn), [licence](https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/license.txt),
  [paper](https://doi.org/10.1088/1748-9326/ac4d4f)
- USGS 3DEP: [programme](https://www.usgs.gov/3d-elevation-program), [copyright](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits),
  [lidar on AWS](https://registry.opendata.aws/usgs-lidar/)
- IGN France: [RGE ALTI](https://www.data.gouv.fr/datasets/rge-alti-r), [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/)
- UK Environment Agency: [LIDAR Composite DTM](https://www.data.gov.uk/dataset/01b3ee39-da3f-47b6-83da-dc98e73a461f/lidar-composite-digital-terrain-model-dtm-1m),
  [OGL v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
- AWS Terrain Tiles: [registry](https://registry.opendata.aws/terrain-tiles/), [sources](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md),
  [attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)
- Mapterhorn: [site](https://mapterhorn.com), [TileJSON](https://tiles.mapterhorn.com/tilejson.json), [attribution](https://download.mapterhorn.com/attribution.json)
- OpenTopography: [API docs](https://portal.opentopography.org/apidocs/)
- ESA WorldCover: [site](https://esa-worldcover.org/en), [AWS registry](https://registry.opendata.aws/esa-worldcover-vito/)
- Dynamic World: [Earth Engine catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1)
- Impact Observatory LULC: [Planetary Computer](https://planetarycomputer.microsoft.com/dataset/io-lulc-annual-v02)
- Copernicus Land: [global land cover](https://land.copernicus.eu/en/products/global-dynamic-land-cover), [data policy](https://land.copernicus.eu/en/data-policy)
- Canopy height: [ETH](https://langnico.github.io/globalcanopyheight/), [ETH paper](https://doi.org/10.1038/s41559-023-02206-6),
  [Meta/WRI](https://registry.opendata.aws/dataforgood-fb-forests/)
- Buildings: [OSM ODbL](https://opendatacommons.org/licenses/odbl/), [OSM produced work](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline),
  [Microsoft](https://github.com/microsoft/GlobalMLBuildingFootprints), [Google Open Buildings](https://sites.research.google/gr/open-buildings/),
  [Open Buildings 2.5D](https://sites.research.google/gr/open-buildings/temporal/)
- Tools: [SPLAT! manual](https://www.qsl.net/kd2bd/splat.pdf), [Signal-Server](https://github.com/Cloud-RF/Signal-Server),
  [Meshtastic Site Planner](https://github.com/meshtastic/meshtastic-site-planner), [CloudRF clutter](https://cloudrf.com/documentation/09-reference-data.html#clutter-data)
- ITU-R: [P.833](https://www.itu.int/rec/R-REC-P.833/en), [P.2108](https://www.itu.int/rec/R-REC-P.2108/en),
  [P.1812](https://www.itu.int/rec/R-REC-P.1812/en), [P.453](https://www.itu.int/rec/R-REC-P.453/en), [P.832](https://www.itu.int/rec/R-REC-P.832/en)
- Basemaps: [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/), [OpenTopoMap](https://opentopomap.org/about),
  [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9), [Sentinel-2 cloudless](https://s2maps.eu),
  [EOX WMTS capabilities](https://tiles.maps.eox.at/wmts/1.0.0/WMTSCapabilities.xml)
- Measured links: [Sálvora](https://zenodo.org/records/13835721), [Antwerp](https://zenodo.org/records/1193563),
  [Kawah Putih](https://zenodo.org/records/23053017), [LR-FHSS outdoor](https://zenodo.org/records/17201713),
  [Urban LoRa (GPL)](https://zenodo.org/records/10380403), [TTN Mapper FAQ](https://docs.ttnmapper.org/FAQ.html),
  [Meshtastic MQTT](https://meshtastic.org/docs/software/integrations/mqtt/), [Meshtastic mesh.proto](https://github.com/meshtastic/protobufs/blob/master/meshtastic/mesh.proto)
