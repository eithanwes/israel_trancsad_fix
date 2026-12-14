# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [Unreleased]

## [0.2.1] - 2026-12-14
- fix Qt6 compatibility: use scoped enum names (`Flag.FlagAdvanced`,
  `Flag.FastInsert`) flagged by the QGIS plugin repository checker

## [0.2.0] - 2026-12-14
- "Fix TransCAD Layer" now picks the shift direction from the input CRS:
  forward for lat/lon layers, inverse for projected (EPSG:2039) layers
- advanced "Shift direction" option to force forward or inverse
- the log explains the decision and reports the shift in metres
- layers exported in WGS 84 are now fixed correctly

## [0.1.4] - 2026-07-20
- reorder operations for robustness

## [0.1.3] - 2026-03-11
- update metadata.txt with new description

## [0.1.2] - 2026-03-11
- add name to credit

## [0.1.1] - 2026-03-08
- prepare for release in QGIS plugin repository

## [0.1.0] - 2026-03-08
- Initial release



[unreleased]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.1.4...v0.2.0
[0.1.4]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/eithanwes/israel_trancsad_fix/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/eithanwes/israel_trancsad_fix/releases/tag/v0.1.0
