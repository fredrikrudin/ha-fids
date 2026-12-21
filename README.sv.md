# ha-fids – Swedavia API FIDS för Home Assistant

🇬🇧 [English](README.md) · 🇸🇪 **Svenska**

Egen integration för Home Assistant som visar **avgångar**, **ankomster** och **kötider i säkerhetskontrollen** för Swedavias flygplatser, med ett Lovelace-kort som ser ut som en riktig flygplatsskärm (FIDS = Flight Information Display System).

> [!IMPORTANT]
> **Inte godkänt av Swedavia.** ha-fids är ett fristående hobbyprojekt. Det är inte utvecklat, godkänt, sponsrat eller supportat av Swedavia AB, och har ingen koppling till Swedavia. Det läser bara Swedavias publika API med din egen prenumerationsnyckel. Se [friskrivningen](#friskrivning).

![FIDS-kortet](docs/card.png)

- ✈️ **Avgångar och ankomster** för någon av Swedavias tio flygplatser (Arlanda, Landvetter, Bromma, Malmö, Luleå, Umeå, Åre Östersund, Visby, Kiruna, Ronneby).
- 🕐 **Kötider i säkerhetskontrollen** per kontroll (Arlanda, Landvetter och Bromma), som sensorer du kan använda i automationer.
- 🖥️ **FIDS-kort** (`custom:swedavia-fids-card`) – följer med, ingen separat installation. Svenska och engelska sida vid sida, statusfärger, codeshare, förseningar med ny tid, markera ditt eget flyg. Fungerar från väggplatta ner till mobil.
- 📉 **Håller sig inom gratisnivån** – en hämtning var 15:e minut som standard; inställningarna visar hur många anrop i månaden dina val ger.
- 🔔 **Bevaka ett flyg** – tryck på en rad i kortet och få pushnotiser till telefonen när gate, tid eller status ändras.
- 🧭 **Installationsguide** – välj flygplats och klistra in nyckeln. En post per flygplats.
- 🌍 **Svenska och engelska** – gränssnittet följer Home Assistants språk.

---

## 1. Skaffa en API-nyckel (gratis)

1. Gå till <https://apideveloper.swedavia.se/> och välj **Sign up**. Bekräfta din e-postadress.
2. Öppna **Products**, välj **FlightInfo** (gratisnivån) och klicka **Subscribe**.
3. Valfritt: gör likadant för **WaitTime** för att få kötider.
4. Öppna din **Profile** och kopiera **primary key** för varje prenumeration.

Gratisnivån ger 10 000 anrop i månaden per API.

## 2. Installera integrationen

### Alternativ A – Marketplace (Home Assistant 2026.11 och senare, rekommenderas)

1. Gå till **Inställningar → Marketplace**.
2. Välj **Lägg till från länk** uppe till höger.
3. Ange `fredrikrudin/ha-fids` och välj **Lägg till**. Välj **Integration** om du får frågan.
4. Installera **Swedavia API FIDS** och starta om Home Assistant.

### Alternativ A2 – HACS (Home Assistant äldre än 2026.11)

1. Öppna **HACS** → meny (⋮) → **Custom repositories**.
2. Lägg till `https://github.com/fredrikrudin/ha-fids` med typen **Integration**.
3. Sök efter **Swedavia API FIDS**, klicka **Download** och starta om Home Assistant.

### Alternativ B – manuellt

1. Ladda ner senaste releasen (eller klona förrådet).
2. Kopiera `custom_components/swedavia_fids` till `<config>/custom_components/`.
3. Starta om Home Assistant.

## 3. Installationsguide

**Inställningar → Enheter och tjänster → Lägg till integration → "Swedavia API FIDS"**

| Fält | |
|---|---|
| Flygplats | En av Swedavias tio flygplatser. Lägg till integrationen igen för fler flygplatser. |
| Prenumerationsnyckel för FlightInfo | Krävs. Testas med ett anrop innan posten skapas. |
| Prenumerationsnyckel för WaitTime | Valfri. Bara Arlanda, Landvetter och Bromma har kötider. |

Om Swedavia senare inte godkänner nyckeln ber Home Assistant om en ny (**Reparationer**).

## 4. Inställningar

**Inställningar → Enheter och tjänster → Swedavia API FIDS → Konfigurera**

| Inställning | Standard | |
|---|---|---|
| Uppdateringsintervall | 15 min | 5–120 minuter. Swedavias egen webbplats uppdateras var 5:e minut. |
| Max antal flyg per tavla | 20 | 5–60. |
| Visa avgångna/landade flyg i | 20 min | Hur länge ett flyg ligger kvar efter avgång eller landning. |
| Hämta ankomster | på | Av halverar antalet FlightInfo-anrop. |
| Prenumerationsnyckel för WaitTime | – | Lägg till, byt eller ta bort den här. |

Från kl. 20:00 hämtas även nästa dags flyg, så att tavlan inte blir tom runt midnatt.

**Anrop i månaden** (visas i inställningarna):

| Intervall | Bara avgångar | Avgångar + ankomster | WaitTime |
|---|---|---|---|
| 5 min | ~10 200 ⚠ | ~20 400 ⚠ | ~8 800 |
| 10 min | ~5 100 | ~10 200 ⚠ | ~4 400 |
| **15 min** | **~3 400** | **~6 800** | **~2 900** |
| 30 min | ~1 700 | ~3 400 | ~1 500 |

⚠ = över gratisnivåns 10 000 anrop i månaden.

## 5. Entiteter

Per flygplats (här Arlanda, `arn`):

| Entitet | Värde | Attribut |
|---|---|---|
| `sensor.swedavia_fids_arn_avgangar` | Antal flyg på tavlan | `flights` (raderna), `airport`, `last_success`, `last_error` |
| `sensor.swedavia_fids_arn_ankomster` | Antal flyg på tavlan | som ovan |
| `sensor.swedavia_fids_arn_bevakade_flyg` | Antal bevakade flyg | `watches` (flyg, tid, gate, status, mottagare, händelser) |
| `sensor.swedavia_fids_arn_security_<kontroll>` | Kötid i minuter (*okänd* vid överfull kö) | `queue_name`, `terminal`, `fast_track`, `overflow` |

Med Home Assistant på engelska heter de `…_departures`, `…_arrivals` och `…_watched_flights`. Kortet hittar dem i båda fallen.

Varje rad i `flights` har: `flight`, `codeshares`, `airline`, `time`, `new_time`, `scheduled`, `expected`, `airport_sv`, `airport_en`, `iata`, `gate`, `terminal`, `belt`, `status_sv`, `status_en`, `status_code` och `category` (`scheduled`, `gate_open`, `go_to_gate`, `boarding`, `final_call`, `gate_closed`, `delayed`, `departed`, `landed`, `baggage`, `cancelled`, `diverted`). Flygraderna sparas inte i historikdatabasen.

## 6. FIDS-kortet

Kortet laddas automatiskt. Lägg till det från kortväljaren (**Swedavia API FIDS**) eller i YAML:

```yaml
type: custom:swedavia-fids-card
entity: sensor.swedavia_fids_arn_avgangar
rows: 10
highlight: SK 1417
```

| Alternativ | Standard | |
|---|---|---|
| `entity` | första avgångstavlan | En avgångs- eller ankomstsensor från integrationen. |
| `rows` | 10 | Antal flyg som visas. |
| `language` | `both` | `both` (svenska och engelska; statusen växlar var 8:e sekund), `sv`, `en` eller `auto` (Home Assistants språk). |
| `show_header` | `true` | Rubrik, flygplats och klocka. |
| `show_clock` | `true` | |
| `show_wait_times` | `true` | Köer i säkerhetskontrollen för samma flygplats, om du lagt till en WaitTime-nyckel. |
| `hide_done` | `false` | Dölj avgångna och landade flyg. |
| `highlight` | – | Flygnummer att markera, kommaseparerade (`SK 1417, BA 771`). Codeshare-nummer fungerar också. |
| `accent` | `#FFC845` | Accentfärg. |
| `title` | – | Ersätter "Avgångar Departures". |

## 7. Bevaka ett flyg

Tryck på en rad i kortet. En panel öppnas med flygets tid, gate, status och flygbolag, och **Bevaka detta flyg**:

![Flygpanelen](docs/panel.png)

1. **Skicka notis till** – notistjänsterna som finns i din Home Assistant. Varje telefon eller platta med Home Assistant-appen blir ett eget val. *Home Assistant (avisering i gränssnittet)* visar notisen i själva Home Assistant.
2. **Meddela vid** – ny gate, ny tid, boarding / sista utrop, gate stängd, inställt / omdirigerat, avgått / landat, och bagageband för ankomster.
3. Tryck **Bevaka**. En bekräftelse kommer direkt, så att du ser att notiserna fungerar.

Bevakade flyg får en 🔔 på tavlan. Tryck på raden igen för att ändra valen eller **Sluta bevaka**.

- **Kollar var 5:e minut** från 3 timmar före flyget till en timme efter (annars ditt inställda intervall). Ett bevakat flyg kostar som mest ungefär 70 extra anrop.
- **Avslutas av sig själv** när flyget har avgått, ställts in, eller (ankomster) när bagagebandet är känt.
- **Klarar omstart** – bevakade flyg sparas.
- Notiser till Home Assistant-appen ersätter varandra, så du ser flygets senaste besked och inte en hög.

### Som tjänster

Kortet använder två tjänster som också fungerar i automationer och skript:

```yaml
action: swedavia_fids.watch_flight
data:
  flight: SK 1417            # codeshare-nummer fungerar också
  notify:
    - mobile_app_min_telefon
  events: [gate, new_time, boarding, cancelled]   # valfritt, alla om det utelämnas
  airport: ARN               # behövs bara om flera flygplatser är tillagda
```

```yaml
action: swedavia_fids.unwatch_flight
data:
  flight: SK 1417
```

Varje ändring på ett bevakat flyg skickar också händelsen `swedavia_fids_flight_update` (`airport`, `flight`, `direction`, `event`, `row`), till exempel för att läsa upp den i en högtalare:

```yaml
triggers:
  - trigger: event
    event_type: swedavia_fids_flight_update
    event_data:
      event: boarding
actions:
  - action: tts.speak
    target:
      entity_id: tts.home_assistant_cloud
    data:
      media_player_entity_id: media_player.kok
      message: "Boarding för {{ trigger.event.data.flight }} vid gate {{ trigger.event.data.row.gate }}"
```

## 8. Exempel med mallsensor

Följ ditt eget flyg med en mallsensor:

```yaml
template:
  - sensor:
      - name: "Mitt flyg"
        state: >
          {% set f = state_attr('sensor.swedavia_fids_arn_avgangar', 'flights')
                     | selectattr('flight', 'eq', 'SK 1417') | first %}
          {{ f.new_time or f.time if f else 'unknown' }}
        attributes:
          gate: >
            {% set f = state_attr('sensor.swedavia_fids_arn_avgangar', 'flights')
                       | selectattr('flight', 'eq', 'SK 1417') | first %}
            {{ f.gate if f else '' }}
```

## Felsökning

- **"Swedavia godkände inte nyckeln"** – kontrollera att du prenumererar på produkten (FlightInfo eller WaitTime) och kopierade *primary key* från din profil.
- **Tom eller konstig tavla** – ladda ner diagnostik (**⋮ → Ladda ner diagnostik** på integrationen). Den visar de senaste raderna och felen, utan nycklarna. Bifoga den gärna i ett ärende.

## Friskrivning

ha-fids är ett fristående, icke-kommersiellt hobbyprojekt.

- Det är **inte utvecklat, godkänt, sponsrat, supportat eller granskat av Swedavia AB**, och har ingen koppling till Swedavia. "Swedavia" och flygplatsnamnen används bara för att beskriva var datan kommer ifrån.
- Datan kommer som den är från Swedavias publika API, utan garanti för att den är korrekt, fullständig eller aktuell. **Kontrollera alltid med flygbolaget, flygplatsens egna skärmar eller [swedavia.se](https://www.swedavia.se) innan du reser.** Notiser kan komma sent eller utebli.
- Du använder API:et med din egen prenumerationsnyckel och enligt villkoren för Swedavias utvecklarportal. Du ansvarar för din nyckel och din användning.
- Programvaran tillhandahålls utan garanti. Upphovspersonerna ansvarar inte för missade flyg, kostnader eller andra följder av att den används.

Frågor om integrationen ställs i [förrådets ärenden](https://github.com/fredrikrudin/ha-fids/issues), inte till Swedavia.

## Licens

[CC BY-NC 4.0](LICENSE) – fri att använda, dela och bearbeta för icke-kommersiellt bruk, med angivande av upphovsperson.
