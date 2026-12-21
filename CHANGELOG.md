# Changelog

🇬🇧 **English** · 🇸🇪 [Svenska](CHANGELOG.sv.md)

All notable changes to **ha-fids (Swedavia FIDS)** are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).
The newest version is at the top. Every release on GitHub is tagged `vX.Y.Z`.

## [Unreleased]

## [1.0.1-beta] – 2026-12-20

### Fixed
- **Deleted flights stayed on the board** (shown in yellow until three hours after departure). Swedavia's status code `DEL` means *Deleted*, not delayed: those flights are now taken off the board.
- A flight more than an hour past its time without a final status leaves the board (was three hours).
- Flight numbers with a three-letter (ICAO) airline code are formatted like the others: `BLX375` → `BLX 375`.
- The card's *Tid Time* heading no longer gets cut off on wide screens.

### Changed
- The card sorts the security queues by terminal and name, with Fast Track after the ordinary queue.

## [1.0.0-beta] – 2026-12-20

### Added
- **Setup guide**: choose one of Swedavia's ten airports and paste the FlightInfo subscription key (tested before the entry is created). An optional WaitTime key adds security wait times. One entry per airport.
- **Sensors**: departures and arrivals boards (number of flights, with the rows in the `flights` attribute) and one sensor per security checkpoint (minutes; *unknown* during queue overflow, as Swedavia advises).
- **Settings**: update interval (15 minutes by default, 5–120), max flights per board, how long departed/landed flights stay, arrivals on/off and the WaitTime key. The form shows the estimated requests a month against the free tier.
- From 20:00 the next day's flights are fetched too.
- The last board is kept through short outages (three intervals, at least 30 minutes) instead of going unavailable.
- **Re-authentication** when Swedavia rejects the FlightInfo key.
- **Diagnostics** download with the keys removed.
- **FIDS card** (`custom:swedavia-fids-card`), bundled and loaded automatically: Swedish and English side by side (the status alternates every 8 seconds), status colours, codeshares, delays with the new time, security queues, highlighted flights, visual editor. Adapts to narrow screens.
- English and Swedish translations.
