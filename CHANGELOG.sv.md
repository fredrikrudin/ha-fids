# Ändringslogg

🇬🇧 [English](CHANGELOG.md) · 🇸🇪 **Svenska**

Alla viktiga ändringar i **ha-fids (Swedavia API FIDS)** dokumenteras här.

Formatet följer [Keep a Changelog](https://keepachangelog.com/sv/1.1.0/) och projektet använder [semantisk versionering](https://semver.org/lang/sv/).
Senaste versionen står överst. Varje release på GitHub taggas `vX.Y.Z`.

## [Ej släppt]

### Rättat
- Filen LICENSE angav Trafikverket som källa till uppgifterna. Nu står det Swedavia. Själva licensen (CC BY-NC 4.0) är oförändrad.

## [1.1.0] – 2026-12-21

### Tillagt
- **Bevaka ett flyg**: tryck på en rad i kortet för att öppna en panel med flygets uppgifter och **Bevaka detta flyg**. Välj vilka notistjänster som får pushnotiser (varje enhet med Home Assistant-appen listas) och för vilka händelser: ny gate, ny tid, boarding / sista utrop, gate stängd, inställt / omdirigerat, avgått / landat och bagageband. En bekräftelse skickas direkt.
- Tjänsterna `swedavia_fids.watch_flight` och `swedavia_fids.unwatch_flight`, även för automationer. Codeshare-nummer fungerar.
- Sensorn **Bevakade flyg** och händelsen `swedavia_fids_flight_update` för varje ändring på ett bevakat flyg.
- När ett bevakat flyg är nära (3 timmar före till 1 timme efter) kollar integrationen var 5:e minut. Bevakningar avslutas av sig själva och klarar omstart.
- **Friskrivning** i README och installationsguiden: projektet är inte utvecklat, godkänt eller supportat av Swedavia AB.

### Ändrat
- Visningsnamnet är nu **Swedavia API FIDS** (var Swedavia FIDS), för att visa att det bygger på det publika API:et och inte är en Swedavia-produkt. Domän, korttyp och entitets-ID:n är oförändrade.
- Kortet byggs en gång och bara innehållet uppdateras, så flygpanelen är kvar öppen medan tavlan uppdateras.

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
