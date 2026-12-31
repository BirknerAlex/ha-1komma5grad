## [2.1.0-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v2.0.0...v2.1.0-dev.1) (2026-12-31)

### 🚀 Features

* assign every entity to its device ([2fe6578](https://github.com/BirknerAlex/ha-1komma5grad/commit/2fe65785485da497dd842e4102457ed4ff849983)), closes [#33](https://github.com/BirknerAlex/ha-1komma5grad/issues/33)

## [2.0.0](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.8.0...v2.0.0) (2026-12-10)

### ⚠ BREAKING CHANGES

* the stored password is deleted on update. Every entry
has to be signed in once through the browser (Home Assistant asks for a
reauthentication), see the Configuration section of the README.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### 🚀 Features

* add a chrome login helper that shows the login callback address ([8e5f1c2](https://github.com/BirknerAlex/ha-1komma5grad/commit/8e5f1c23de0efb1fe46fb1c64a5e67068b9ec22a))
* sign in through the browser instead of with the password ([16376f0](https://github.com/BirknerAlex/ha-1komma5grad/commit/16376f08cd645ae626fa4df816d806a7827de15a)), closes [#63](https://github.com/BirknerAlex/ha-1komma5grad/issues/63) [#64](https://github.com/BirknerAlex/ha-1komma5grad/issues/64) [#63](https://github.com/BirknerAlex/ha-1komma5grad/issues/63) [#64](https://github.com/BirknerAlex/ha-1komma5grad/issues/64) [#65](https://github.com/BirknerAlex/ha-1komma5grad/issues/65)

## [2.0.0-dev.2](https://github.com/BirknerAlex/ha-1komma5grad/compare/v2.0.0-dev.1...v2.0.0-dev.2) (2026-12-10)

### 🚀 Features

* add a chrome login helper that shows the login callback address ([8e5f1c2](https://github.com/BirknerAlex/ha-1komma5grad/commit/8e5f1c23de0efb1fe46fb1c64a5e67068b9ec22a))

## [2.0.0-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.8.0...v2.0.0-dev.1) (2026-12-09)

### ⚠ BREAKING CHANGES

* the stored password is deleted on update. Every entry
has to be signed in once through the browser (Home Assistant asks for a
reauthentication), see the Configuration section of the README.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### 🚀 Features

* sign in through the browser instead of with the password ([16376f0](https://github.com/BirknerAlex/ha-1komma5grad/commit/16376f08cd645ae626fa4df816d806a7827de15a)), closes [#63](https://github.com/BirknerAlex/ha-1komma5grad/issues/63) [#64](https://github.com/BirknerAlex/ha-1komma5grad/issues/64) [#63](https://github.com/BirknerAlex/ha-1komma5grad/issues/63) [#64](https://github.com/BirknerAlex/ha-1komma5grad/issues/64) [#65](https://github.com/BirknerAlex/ha-1komma5grad/issues/65)

## [1.8.0](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.7.1...v1.8.0) (2026-10-20)

### 🚀 Features

* add battery and heat pump decision sensors and plan calendars, document them ([a5be6e2](https://github.com/BirknerAlex/ha-1komma5grad/commit/a5be6e284ca59b6daa4cfa46415ad6d4824268fe))
* expose Heartbeat AI battery decisions as binary sensor ([d9a637d](https://github.com/BirknerAlex/ha-1komma5grad/commit/d9a637d56769027f980a477f00ddb2b6098488ec))

### 🛠️ Fixes

* read the electricity price of the current 15 minute slot ([b1a29bb](https://github.com/BirknerAlex/ha-1komma5grad/commit/b1a29bb29debc410dfa6b6820a11bf2aaec2c70e))
* report market price in EUR/kWh and merge adjacent slots ([2b9178d](https://github.com/BirknerAlex/ha-1komma5grad/commit/2b9178d49607c7cee6331d8da65b0824971b82fb))

## [1.8.0-dev.3](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.8.0-dev.2...v1.8.0-dev.3) (2026-10-20)

### 🚀 Features

* add battery and heat pump decision sensors and plan calendars, document them ([a5be6e2](https://github.com/BirknerAlex/ha-1komma5grad/commit/a5be6e284ca59b6daa4cfa46415ad6d4824268fe))

## [1.8.0-dev.2](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.8.0-dev.1...v1.8.0-dev.2) (2026-10-20)

### 🛠️ Fixes

* read the electricity price of the current 15 minute slot ([b1a29bb](https://github.com/BirknerAlex/ha-1komma5grad/commit/b1a29bb29debc410dfa6b6820a11bf2aaec2c70e))

## [1.8.0-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.7.1...v1.8.0-dev.1) (2026-10-20)

### 🛠️ Fixes

* report market price in EUR/kWh and merge adjacent slots ([2b9178d](https://github.com/BirknerAlex/ha-1komma5grad/commit/2b9178d49607c7cee6331d8da65b0824971b82fb))

### 🚀 Features

* expose Heartbeat AI battery decisions as binary sensor ([d9a637d](https://github.com/BirknerAlex/ha-1komma5grad/commit/d9a637d56769027f980a477f00ddb2b6098488ec))

## [1.7.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.7.0...v1.7.1) (2026-10-20)

### 🛠️ Fixes

* stop retrying rejected credentials and add reauth flow ([1705bc4](https://github.com/BirknerAlex/ha-1komma5grad/commit/1705bc475ee08597e8a694af70117d0f6833edbc))

## [1.7.1-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.7.0...v1.7.1-dev.1) (2026-10-20)

### 🛠️ Fixes

* stop retrying rejected credentials and add reauth flow ([1705bc4](https://github.com/BirknerAlex/ha-1komma5grad/commit/1705bc475ee08597e8a694af70117d0f6833edbc))

## [1.7.0](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.6.2...v1.7.0) (2026-10-20)

### 🚀 Features

* set target SoC and departure time for smart charge ([2cf4c8d](https://github.com/BirknerAlex/ha-1komma5grad/commit/2cf4c8dfddb12a624a218ecc636056b4d881c6cb))

### 🛠️ Fixes

* use datetime.UTC alias to satisfy ruff UP017 ([1c03ae6](https://github.com/BirknerAlex/ha-1komma5grad/commit/1c03ae61ad2a3e27972f30bb288fa6d4843e5253))

## [1.7.0-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.6.3-dev.1...v1.7.0-dev.1) (2026-10-20)

### 🚀 Features

* set target SoC and departure time for smart charge ([2cf4c8d](https://github.com/BirknerAlex/ha-1komma5grad/commit/2cf4c8dfddb12a624a218ecc636056b4d881c6cb))

## [1.6.3-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.6.2...v1.6.3-dev.1) (2026-10-20)

### 🛠️ Fixes

* use datetime.UTC alias to satisfy ruff UP017 ([1c03ae6](https://github.com/BirknerAlex/ha-1komma5grad/commit/1c03ae61ad2a3e27972f30bb288fa6d4843e5253))

## [1.6.2](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.6.1...v1.6.2) (2026-10-02)

### 🛠️ Fixes

* update links after renaming repository to ha-1komma5grad ([d62a8b7](https://github.com/BirknerAlex/ha-1komma5grad/commit/d62a8b75bf9ab7af60ba68bad07fcfd41720356e))

## [1.6.2-dev.1](https://github.com/BirknerAlex/ha-1komma5grad/compare/v1.6.1...v1.6.2-dev.1) (2026-10-02)

### 🛠️ Fixes

* update links after renaming repository to ha-1komma5grad ([d62a8b7](https://github.com/BirknerAlex/ha-1komma5grad/commit/d62a8b75bf9ab7af60ba68bad07fcfd41720356e))

## [1.6.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.6.0...v1.6.1) (2026-10-02)

### 🛠️ Fixes

* update API availability check in README ([5ee5cf5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5ee5cf54368d74da85556c56e445dd7fc5b3735f))

## [1.6.1-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.6.0...v1.6.1-dev.1) (2026-10-02)

### 🛠️ Fixes

* update API availability check in README ([5ee5cf5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5ee5cf54368d74da85556c56e445dd7fc5b3735f))

## [1.6.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.0...v1.6.0) (2026-10-02)

### 🛠️ Fixes

* align with current Heartbeat API, fix heat pumps, add price sensors ([ab271b9](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ab271b9e95b7285d0efc98db874235402cfd34f6))
* isolate per-endpoint API failures in coordinator refresh ([#40](https://github.com/BirknerAlex/hacs_1komma5grad/issues/40)) ([5013670](https://github.com/BirknerAlex/hacs_1komma5grad/commit/50136704643d789a9b5cc2d6144e3a766432f23d))
* resolve lint findings and restore lint/basedpyright as blocking CI checks ([27e550c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/27e550cc4ec3735c2649cd6850dc0f53ef7d1b19)), closes [#40](https://github.com/BirknerAlex/hacs_1komma5grad/issues/40)
* support multiple EV chargers per system ([#44](https://github.com/BirknerAlex/hacs_1komma5grad/issues/44)) ([f76d6d5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f76d6d547543b927332b184d896095b2e85a3e40))
* throttle market-prices requests to respect API rate limit ([#45](https://github.com/BirknerAlex/hacs_1komma5grad/issues/45)) ([41e7c52](https://github.com/BirknerAlex/hacs_1komma5grad/commit/41e7c5205dfb153073d6f0496dc03d26cb5b8ba0))

### 🚀 Features

* add per-charger power sensors for multi-charger systems ([#44](https://github.com/BirknerAlex/hacs_1komma5grad/issues/44)) ([215d4f2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/215d4f2b6917cd04ed070ccb39546737c10d41a8))
* opt-in diagnostics via an isolated Sentry client ([4032641](https://github.com/BirknerAlex/hacs_1komma5grad/commit/4032641c8c57f44ca1d0e55e3a3c48071ceab33f))

## [1.6.0-dev.4](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.6.0-dev.3...v1.6.0-dev.4) (2026-10-02)

### 🛠️ Fixes

* align with current Heartbeat API, fix heat pumps, add price sensors ([ab271b9](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ab271b9e95b7285d0efc98db874235402cfd34f6))

## [1.6.0-dev.3](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.6.0-dev.2...v1.6.0-dev.3) (2026-10-01)

### 🚀 Features

* add per-charger power sensors for multi-charger systems ([#44](https://github.com/BirknerAlex/hacs_1komma5grad/issues/44)) ([215d4f2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/215d4f2b6917cd04ed070ccb39546737c10d41a8))

## [1.6.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.6.0-dev.1...v1.6.0-dev.2) (2026-10-01)

### 🛠️ Fixes

* support multiple EV chargers per system ([#44](https://github.com/BirknerAlex/hacs_1komma5grad/issues/44)) ([f76d6d5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f76d6d547543b927332b184d896095b2e85a3e40))

## [1.6.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.1-dev.2...v1.6.0-dev.1) (2026-10-01)

### 🚀 Features

* opt-in diagnostics via an isolated Sentry client ([4032641](https://github.com/BirknerAlex/hacs_1komma5grad/commit/4032641c8c57f44ca1d0e55e3a3c48071ceab33f))

## [1.5.1-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.1-dev.1...v1.5.1-dev.2) (2026-10-01)

### 🛠️ Fixes

* throttle market-prices requests to respect API rate limit ([#45](https://github.com/BirknerAlex/hacs_1komma5grad/issues/45)) ([41e7c52](https://github.com/BirknerAlex/hacs_1komma5grad/commit/41e7c5205dfb153073d6f0496dc03d26cb5b8ba0))

## [1.5.1-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.0...v1.5.1-dev.1) (2026-08-23)

### 🛠️ Fixes

* isolate per-endpoint API failures in coordinator refresh ([#40](https://github.com/BirknerAlex/hacs_1komma5grad/issues/40)) ([5013670](https://github.com/BirknerAlex/hacs_1komma5grad/commit/50136704643d789a9b5cc2d6144e3a766432f23d))
* resolve lint findings and restore lint/basedpyright as blocking CI checks ([27e550c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/27e550cc4ec3735c2649cd6850dc0f53ef7d1b19)), closes [#40](https://github.com/BirknerAlex/hacs_1komma5grad/issues/40)

## [1.5.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.4.1...v1.5.0) (2026-06-03)

### 🚀 Features

* Add device registry support for entities ([#33](https://github.com/BirknerAlex/hacs_1komma5grad/issues/33)) ([8f4f07e](https://github.com/BirknerAlex/hacs_1komma5grad/commit/8f4f07e525185cffb7528c809aaf873077a97d84))
* Persist energy sensors across restarts and add daily energy sensors ([b986849](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b9868498c1c4b1b5d88624c95a03554d665b5a19)), closes [#38](https://github.com/BirknerAlex/hacs_1komma5grad/issues/38)
* Source daily energy sensors from measured energy-historical API ([bb9a0e6](https://github.com/BirknerAlex/hacs_1komma5grad/commit/bb9a0e6b98bbacb558b190f35a4a40dd0e673aa4))

## [1.5.0-dev.3](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.0-dev.2...v1.5.0-dev.3) (2026-05-29)

### 🚀 Features

* Source daily energy sensors from measured energy-historical API ([bb9a0e6](https://github.com/BirknerAlex/hacs_1komma5grad/commit/bb9a0e6b98bbacb558b190f35a4a40dd0e673aa4))

## [1.5.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.5.0-dev.1...v1.5.0-dev.2) (2026-05-29)

### 🚀 Features

* Persist energy sensors across restarts and add daily energy sensors ([b986849](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b9868498c1c4b1b5d88624c95a03554d665b5a19)), closes [#38](https://github.com/BirknerAlex/hacs_1komma5grad/issues/38)

## [1.5.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.4.1...v1.5.0-dev.1) (2026-03-29)

### 🚀 Features

* Add device registry support for entities ([#33](https://github.com/BirknerAlex/hacs_1komma5grad/issues/33)) ([8f4f07e](https://github.com/BirknerAlex/hacs_1komma5grad/commit/8f4f07e525185cffb7528c809aaf873077a97d84))

## [1.4.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.4.0...v1.4.1) (2026-03-29)

### 🛠️ Fixes

* Use 15-min price resolution and correct CET timezone handling ([7a36a92](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7a36a92443089d05a18259946b6e1628087f3b34)), closes [#35](https://github.com/BirknerAlex/hacs_1komma5grad/issues/35)

### 📔 Docs

* Update README with EV SoC sync example and fix automation format ([2f35ba7](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2f35ba7fa27c86eaf8b401c1ced014e7b822f37d))

## [1.4.1-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.4.0...v1.4.1-dev.1) (2026-03-29)

### 🛠️ Fixes

* Use 15-min price resolution and correct CET timezone handling ([7a36a92](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7a36a92443089d05a18259946b6e1628087f3b34)), closes [#35](https://github.com/BirknerAlex/hacs_1komma5grad/issues/35)

### 📔 Docs

* Update README with EV SoC sync example and fix automation format ([2f35ba7](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2f35ba7fa27c86eaf8b401c1ced014e7b822f37d))

## [1.4.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.1...v1.4.0) (2026-02-27)

### 🛠️ Fixes

* Add missing category parameter to HACS installation button URL ([c57d473](https://github.com/BirknerAlex/hacs_1komma5grad/commit/c57d47308a89f7948f49085c7f776e8723478f30)), closes [#30](https://github.com/BirknerAlex/hacs_1komma5grad/issues/30)
* Handle EMS settings API failure gracefully for newer Heartbeat ([f068f7c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f068f7cecf24fdb410326eb70c0d5114dbd96d0e))
* Improve token refresh resilience after internet outage ([5097b1a](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5097b1a28163abb1cf52bc949ba36a7e71990206)), closes [#31](https://github.com/BirknerAlex/hacs_1komma5grad/issues/31)

### 🚀 Features

* Add electricity price forecast attributes and update README ([6103ef3](https://github.com/BirknerAlex/hacs_1komma5grad/commit/6103ef36cc89b1d46599a6f6955c28637f7ffa6e))
* Migrate API to v3/v4, fix EV entity discovery, add test suite ([a73c848](https://github.com/BirknerAlex/hacs_1komma5grad/commit/a73c848dfc319c8a3ca317d9119a01b584a76b3b)), closes [#21](https://github.com/BirknerAlex/hacs_1komma5grad/issues/21)

## [1.4.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.4.0-dev.1...v1.4.0-dev.2) (2026-02-27)

### 🛠️ Fixes

* Handle EMS settings API failure gracefully for newer Heartbeat ([f068f7c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f068f7cecf24fdb410326eb70c0d5114dbd96d0e))

## [1.4.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.2-dev.1...v1.4.0-dev.1) (2026-02-27)

### 🚀 Features

* Add electricity price forecast attributes and update README ([6103ef3](https://github.com/BirknerAlex/hacs_1komma5grad/commit/6103ef36cc89b1d46599a6f6955c28637f7ffa6e))
* Migrate API to v3/v4, fix EV entity discovery, add test suite ([a73c848](https://github.com/BirknerAlex/hacs_1komma5grad/commit/a73c848dfc319c8a3ca317d9119a01b584a76b3b)), closes [#21](https://github.com/BirknerAlex/hacs_1komma5grad/issues/21)

## [1.3.2-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.1...v1.3.2-dev.1) (2026-02-27)

### 🛠️ Fixes

* Add missing category parameter to HACS installation button URL ([c57d473](https://github.com/BirknerAlex/hacs_1komma5grad/commit/c57d47308a89f7948f49085c7f776e8723478f30)), closes [#30](https://github.com/BirknerAlex/hacs_1komma5grad/issues/30)
* Improve token refresh resilience after internet outage ([5097b1a](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5097b1a28163abb1cf52bc949ba36a7e71990206)), closes [#31](https://github.com/BirknerAlex/hacs_1komma5grad/issues/31)

## [1.3.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.0...v1.3.1) (2026-01-13)

### 🛠️ Fixes

* Handle missing `manualSoc` when retrieving EV charger state of charge ([ef23a03](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ef23a03dc1c314f052d34b7fa44e0765c77ca0f8))

## [1.3.1-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.0...v1.3.1-dev.1) (2026-01-13)

### 🛠️ Fixes

* Handle missing `manualSoc` when retrieving EV charger state of charge ([ef23a03](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ef23a03dc1c314f052d34b7fa44e0765c77ca0f8))

## [1.3.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.1...v1.3.0) (2025-12-01)

### 📔 Docs

* Updated README to match latest information ([7905d2b](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7905d2bcd77118e49b0b8e94a4f55323ab12fb0a))

### 🚀 Features

* Added custom scrape interval settings ([ba5cf3d](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ba5cf3de5a57b1b09c4d4d15bf2214da6f67e8ec)), closes [#15](https://github.com/BirknerAlex/hacs_1komma5grad/issues/15)
* Added EV state of charge entity ([7c539f2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7c539f2bc00a8f0d45f462adc90a052c2f2d33cf))

## [1.3.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.3.0-dev.1...v1.3.0-dev.2) (2025-12-01)

### 🚀 Features

* Added custom scrape interval settings ([7cd0b34](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7cd0b34ddb583ea89a8d3f2cd94023587bd6df6b)), closes [#15](https://github.com/BirknerAlex/hacs_1komma5grad/issues/15)

## [1.3.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.1...v1.3.0-dev.1) (2025-12-01)

### 🚀 Features

* Added EV state of charge entity ([9298cc9](https://github.com/BirknerAlex/hacs_1komma5grad/commit/9298cc98758fd75628a004ae4dea49fc43f0c7b0))

## [1.2.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.0...v1.2.1) (2025-07-16)

### 🛠️ Fixes

* Migrated price API to v2 because v1 has shut down ([b39dc0c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b39dc0c56cf1fa8105a88ee4022dcc066da08279))

## [1.2.1-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.0...v1.2.1-dev.1) (2025-07-16)

### 🛠️ Fixes

* Migrated price API to v2 because v1 has shut down ([b39dc0c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b39dc0c56cf1fa8105a88ee4022dcc066da08279))

## [1.2.0-dev.3](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.0-dev.2...v1.2.0-dev.3) (2025-07-15)

### 🛠️ Fixes

* Migrated price API to v2 because v1 has shut down ([52fa88f](https://github.com/BirknerAlex/hacs_1komma5grad/commit/52fa88f30e1b656040aba2cae21b3f5c2ed4cb91))

## [1.2.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.1.0...v1.2.0) (2025-05-04)

### 🛠️ Fixes

* Electricity price sensor fails if no Dynamic Pulse subscription exists ([3db2872](https://github.com/BirknerAlex/hacs_1komma5grad/commit/3db28728dcf1c72067dd6b312743e06806df1fbb))
* Fix error when price data not existing ([c2b7a0d](https://github.com/BirknerAlex/hacs_1komma5grad/commit/c2b7a0d7224beae684c17759e9542b2ab626a6f9))

### 🚀 Features

* Added energy sensor to track kW/h for certain sensors ([c8e353c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/c8e353ccf79549ffbb6fe5254e2319a164a19755))
* Migrate battery power sensors to 2 separate sensors for in and out ([8d0c077](https://github.com/BirknerAlex/hacs_1komma5grad/commit/8d0c077c91fa8cd69ea319d20ddfcba0b1f88e5f))

## [1.2.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.2.0-dev.1...v1.2.0-dev.2) (2025-05-04)

### 🛠️ Fixes

* Fix error when price data not existing ([2066a94](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2066a94b96140461b6a76ecf88a75c63b37c1bdd))

## [1.2.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.1.0...v1.2.0-dev.1) (2025-04-28)

### 🚀 Features

* Added energy sensor to track kW/h for certain sensors ([b33d93b](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b33d93b1475149e6a87e826c7ab34bf77a521951))
* Migrate battery power sensors to 2 separate sensors for in and out ([202f783](https://github.com/BirknerAlex/hacs_1komma5grad/commit/202f7836f80d5b18ff6e3377b3971c93b62fae8a))

### 🛠️ Fixes

* Electricity price sensor fails if no Dynamic Pulse subscription exists ([962981c](https://github.com/BirknerAlex/hacs_1komma5grad/commit/962981cea8fca788c8c31088da85bec1b4a13378))

## [1.1.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.4...v1.1.0) (2025-04-27)

### 🚀 Features

* Added Battery sensors for power and state of charge ([47840cb](https://github.com/BirknerAlex/hacs_1komma5grad/commit/47840cb7b76afaad7eac9f7d0672e5848c6eed57)), closes [#8](https://github.com/BirknerAlex/hacs_1komma5grad/issues/8)

### 🛠️ Fixes

* Fix price calculation by calculating it by myself instead of use API response ([fa62cfa](https://github.com/BirknerAlex/hacs_1komma5grad/commit/fa62cfafea54ac671a90ed479d6e6fadb9d15d9b)), closes [#7](https://github.com/BirknerAlex/hacs_1komma5grad/issues/7)

## [1.1.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.5-dev.1...v1.1.0-dev.1) (2025-04-27)

### 🚀 Features

* Added Battery sensors for power and state of charge ([3aa8d68](https://github.com/BirknerAlex/hacs_1komma5grad/commit/3aa8d6874e25ed2d44089781ff522be503b554ec)), closes [#8](https://github.com/BirknerAlex/hacs_1komma5grad/issues/8)

## [1.0.5-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.4...v1.0.5-dev.1) (2025-04-27)

### 🛠️ Fixes

* Fix price calculation by calculating it by myself instead of use API response ([5de8b88](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5de8b88fbb1cbe25c6ae38cc612756b62b72aad2)), closes [#7](https://github.com/BirknerAlex/hacs_1komma5grad/issues/7)

## [1.0.4](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.3...v1.0.4) (2024-12-23)

### 🛠️ Fixes

* Handle missing refresh token properly ([5cb3533](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5cb35337b0eccbe6fe3112d6ca703e9a8457579b))

## [1.0.4-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.3...v1.0.4-dev.1) (2024-12-23)

### 🛠️ Fixes

* Handle missing refresh token properly ([5cb3533](https://github.com/BirknerAlex/hacs_1komma5grad/commit/5cb35337b0eccbe6fe3112d6ca703e9a8457579b))

## [1.0.3](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2...v1.0.3) (2024-12-03)

### 🛠️ Fixes

* **pricing:** Add VAT to energy price sensor ([6c8453e](https://github.com/BirknerAlex/hacs_1komma5grad/commit/6c8453ea8491bf6e642f8a49b202290f4ca61a13))

## [1.0.3-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2...v1.0.3-dev.1) (2024-12-03)

### 🛠️ Fixes

* **pricing:** Add VAT to energy price sensor ([6c8453e](https://github.com/BirknerAlex/hacs_1komma5grad/commit/6c8453ea8491bf6e642f8a49b202290f4ca61a13))

## [1.0.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.1...v1.0.2) (2024-12-03)

### 🛠️ Fixes

* Handle expired token and refresh if needed ([012d865](https://github.com/BirknerAlex/hacs_1komma5grad/commit/012d8654b5fe56a438c8e3e55b5dfaf39f4e1aed))
* **ci:** Fetch tags for release ([aca374f](https://github.com/BirknerAlex/hacs_1komma5grad/commit/aca374f3cc906ae6cb36a81feafab4209e8927bd))
* **deps:** Remove deps since they are both already provided by homeassistant-core ([f49f744](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f49f74467b3a61da61a8cd9911cdb90d3fa813d1))
* **integration:** Fix EMS switch missing unique_id property ([ce0e9d2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ce0e9d202086d291f0933532a780d6dc067b0160))
* **linting:** Fix linting issues and replace linter with ruff ([1b5edc5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/1b5edc5b59e612ef9266eb1951825321c4582860))
* **repo:** Cleanup pycache files from git repository ([d2f1074](https://github.com/BirknerAlex/hacs_1komma5grad/commit/d2f10747792ffddce421ddbf93b4bfad9a9643e9))
* **repo:** Cleanup pycache files from git repository ([2076f31](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2076f3153f0e47261dc105cd731bf9e1e291e4ea))

### 📔 Docs

* **readme:** Added Installation button ([f40df7d](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f40df7db9785600b14123e91cf154e0bb0782875))

## [1.0.2-dev.6](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2-dev.5...v1.0.2-dev.6) (2024-12-03)

### 🛠️ Fixes

* **ci:** Fetch tags for release ([aca374f](https://github.com/BirknerAlex/hacs_1komma5grad/commit/aca374f3cc906ae6cb36a81feafab4209e8927bd))

## [1.0.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.1...v1.0.2) (2024-12-03)

### 🛠️ Fixes

* Handle expired token and refresh if needed ([012d865](https://github.com/BirknerAlex/hacs_1komma5grad/commit/012d8654b5fe56a438c8e3e55b5dfaf39f4e1aed))
* **deps:** Remove deps since they are both already provided by homeassistant-core ([f49f744](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f49f74467b3a61da61a8cd9911cdb90d3fa813d1))
* **integration:** Fix EMS switch missing unique_id property ([ce0e9d2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ce0e9d202086d291f0933532a780d6dc067b0160))
* **linting:** Fix linting issues and replace linter with ruff ([1b5edc5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/1b5edc5b59e612ef9266eb1951825321c4582860))
* **repo:** Cleanup pycache files from git repository ([d2f1074](https://github.com/BirknerAlex/hacs_1komma5grad/commit/d2f10747792ffddce421ddbf93b4bfad9a9643e9))
* **repo:** Cleanup pycache files from git repository ([2076f31](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2076f3153f0e47261dc105cd731bf9e1e291e4ea))

### 📔 Docs

* **readme:** Added Installation button ([f40df7d](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f40df7db9785600b14123e91cf154e0bb0782875))

## [1.0.2-dev.5](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2-dev.4...v1.0.2-dev.5) (2024-12-03)

### 🛠️ Fixes

* **deps:** Remove deps since they are both already provided by homeassistant-core ([f49f744](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f49f74467b3a61da61a8cd9911cdb90d3fa813d1))

## [1.0.2-dev.4](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2-dev.3...v1.0.2-dev.4) (2024-11-26)

### 🛠️ Fixes

* Handle expired token and refresh if needed ([012d865](https://github.com/BirknerAlex/hacs_1komma5grad/commit/012d8654b5fe56a438c8e3e55b5dfaf39f4e1aed))

## [1.0.2-dev.3](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2-dev.2...v1.0.2-dev.3) (2024-11-19)

### 🛠️ Fixes

* **repo:** Cleanup pycache files from git repository ([d2f1074](https://github.com/BirknerAlex/hacs_1komma5grad/commit/d2f10747792ffddce421ddbf93b4bfad9a9643e9))

## [1.0.2-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.2-dev.1...v1.0.2-dev.2) (2024-11-19)

### 🛠️ Fixes

* **repo:** Cleanup pycache files from git repository ([2076f31](https://github.com/BirknerAlex/hacs_1komma5grad/commit/2076f3153f0e47261dc105cd731bf9e1e291e4ea))

### 📔 Docs

* **readme:** Added Installation button ([f40df7d](https://github.com/BirknerAlex/hacs_1komma5grad/commit/f40df7db9785600b14123e91cf154e0bb0782875))

## [1.0.2-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.1...v1.0.2-dev.1) (2024-11-19)

### 🛠️ Fixes

* **integration:** Fix EMS switch missing unique_id property ([ce0e9d2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/ce0e9d202086d291f0933532a780d6dc067b0160))
* **linting:** Fix linting issues and replace linter with ruff ([1b5edc5](https://github.com/BirknerAlex/hacs_1komma5grad/commit/1b5edc5b59e612ef9266eb1951825321c4582860))

## [1.0.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.0...v1.0.1) (2024-11-19)

### 🛠️ Fixes

* **ci:** Update release configuration ([65efea7](https://github.com/BirknerAlex/hacs_1komma5grad/commit/65efea7382736ea80a3f8331086ffcc2345a63bf))

## [1.0.0-dev.2](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.0-dev.1...v1.0.0-dev.2) (2024-11-19)

### 🛠️ Fixes

* **ci:** Update release configuration ([7a689e0](https://github.com/BirknerAlex/hacs_1komma5grad/commit/7a689e0dcb67f3a3188a8fdc41fe4c1ffcc7fb97))

## [1.0.0-dev.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/...v1.0.0-dev.1) (2024-11-19)

### 🛠️ Fixes

* **ci:** Update CI configuration for dev release ([1e63b54](https://github.com/BirknerAlex/hacs_1komma5grad/commit/1e63b54ac06884f0411cc5f3844a89c0c9f00144))

### 🚀 Features

* **integration:** Initial Release ([fbee574](https://github.com/BirknerAlex/hacs_1komma5grad/commit/fbee5743ae4995bb2689d4c114f9d2a40c1df9e3))

## [1.0.0](https://github.com/BirknerAlex/hacs_1komma5grad/compare/...v1.0.0) (2024-11-19)

### 🚀 Features

* **integration:** Initial Release ([fbee574](https://github.com/BirknerAlex/hacs_1komma5grad/commit/fbee5743ae4995bb2689d4c114f9d2a40c1df9e3))

## [1.0.1](https://github.com/BirknerAlex/hacs_1komma5grad/compare/v1.0.0...v1.0.1) (2024-11-19)

### 🛠️ Fixes

* **ci:** Fixing CI configuration ([b7acfb2](https://github.com/BirknerAlex/hacs_1komma5grad/commit/b7acfb27b2c36e2c7daf4aeee4994b44361ce6ca))
