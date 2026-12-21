# Ändringslogg

🇬🇧 [English](CHANGELOG.md) · 🇸🇪 **Svenska**

Alla viktiga ändringar i **ha-fids (Swedavia FIDS)** dokumenteras här.

Formatet följer [Keep a Changelog](https://keepachangelog.com/sv/1.1.0/) och projektet använder [semantisk versionering](https://semver.org/lang/sv/).
Senaste versionen står överst. Varje release på GitHub taggas `vX.Y.Z`.

## [Ej släppt]

## [1.0.1-beta] – 2026-12-20

### Rättat
- **Raderade flyg låg kvar på tavlan** (visades i gult upp till tre timmar efter avgång). Swedavias statuskod `DEL` betyder *Deleted* (raderad), inte försenad: de flygen tas nu bort från tavlan.
- Ett flyg som är mer än en timme efter sin tid utan slutstatus tas bort från tavlan (var tre timmar).
- Flygnummer med trebokstavig (ICAO) flygbolagskod formateras som de andra: `BLX375` → `BLX 375`.
- Kortets rubrik *Tid Time* klipps inte längre av på breda skärmar.

### Ändrat
- Kortet sorterar köerna i säkerhetskontrollen efter terminal och namn, med Fast Track efter den vanliga kön.

## [1.0.0-beta] – 2026-12-20

### Tillagt
- **Installationsguide**: välj en av Swedavias tio flygplatser och klistra in prenumerationsnyckeln för FlightInfo (testas innan posten skapas). En valfri WaitTime-nyckel lägger till kötider i säkerhetskontrollen. En post per flygplats.
- **Sensorer**: avgångs- och ankomsttavlor (antal flyg, med raderna i attributet `flights`) och en sensor per säkerhetskontroll (minuter; *okänd* vid överfull kö, som Swedavia rekommenderar).
- **Inställningar**: uppdateringsintervall (15 minuter som standard, 5–120), max antal flyg per tavla, hur länge avgångna/landade flyg ligger kvar, ankomster på/av och WaitTime-nyckeln. Formuläret visar uppskattat antal anrop i månaden mot gratisnivån.
- Från kl. 20:00 hämtas även nästa dags flyg.
- Senaste tavlan behålls vid korta avbrott (tre intervall, minst 30 minuter) i stället för att bli otillgänglig.
- **Ny autentisering** när Swedavia inte godkänner FlightInfo-nyckeln.
- **Diagnostik** att ladda ner, utan nycklarna.
- **FIDS-kort** (`custom:swedavia-fids-card`), följer med och laddas automatiskt: svenska och engelska sida vid sida (statusen växlar var 8:e sekund), statusfärger, codeshare, förseningar med ny tid, köer i säkerhetskontrollen, markerade flyg, visuell redigerare. Anpassar sig till smala skärmar.
- Engelska och svenska översättningar.
