# ha-fids – Swedavia FIDS för Home Assistant

🇬🇧 [English](README.md) · 🇸🇪 **Svenska**

Egen integration för Home Assistant som visar **avgångar**, **ankomster** och **kötider i säkerhetskontrollen** för Swedavias flygplatser, med ett Lovelace-kort som ser ut som en riktig flygplatsskärm (FIDS = Flight Information Display System).

> **Obs:** Det här är ett fristående hobbyprojekt och ingen officiell Swedavia-produkt. Det använder Swedavias publika API med din egen prenumerationsnyckel.

![FIDS-kortet](docs/card.png)

- ✈️ **Avgångar och ankomster** för någon av Swedavias tio flygplatser (Arlanda, Landvetter, Bromma, Malmö, Luleå, Umeå, Åre Östersund, Visby, Kiruna, Ronneby).
- 🕐 **Kötider i säkerhetskontrollen** per kontroll (Arlanda, Landvetter och Bromma), som sensorer du kan använda i automationer.
- 🖥️ **FIDS-kort** (`custom:swedavia-fids-card`) – följer med, ingen separat installation. Svenska och engelska sida vid sida, statusfärger, codeshare, förseningar med ny tid, markera ditt eget flyg. Fungerar från väggplatta ner till mobil.
- 📉 **Håller sig inom gratisnivån** – en hämtning var 15:e minut som standard; inställningarna visar hur många anrop i månaden dina val ger.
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
4. Installera **Swedavia FIDS** och starta om Home Assistant.

### Alternativ A2 – HACS (Home Assistant äldre än 2026.11)

1. Öppna **HACS** → meny (⋮) → **Custom repositories**.
2. Lägg till `https://github.com/fredrikrudin/ha-fids` med typen **Integration**.
3. Sök efter **Swedavia FIDS**, klicka **Download** och starta om Home Assistant.

### Alternativ B – manuellt

1. Ladda ner senaste releasen (eller klona förrådet).
2. Kopiera `custom_components/swedavia_fids` till `<config>/custom_components/`.
3. Starta om Home Assistant.

## 3. Installationsguide

**Inställningar → Enheter och tjänster → Lägg till integration → "Swedavia FIDS"**

| Fält | |
|---|---|
| Flygplats | En av Swedavias tio flygplatser. Lägg till integrationen igen för fler flygplatser. |
| Prenumerationsnyckel för FlightInfo | Krävs. Testas med ett anrop innan posten skapas. |
| Prenumerationsnyckel för WaitTime | Valfri. Bara Arlanda, Landvetter och Bromma har kötider. |

Om Swedavia senare inte godkänner nyckeln ber Home Assistant om en ny (**Reparationer**).

## 4. Inställningar

**Inställningar → Enheter och tjänster → Swedavia FIDS → Konfigurera**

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
| `sensor.swedavia_fids_arn_security_<kontroll>` | Kötid i minuter (*okänd* vid överfull kö) | `queue_name`, `terminal`, `fast_track`, `overflow` |

Med Home Assistant på engelska heter de `…_departures` och `…_arrivals`. Kortet hittar dem i båda fallen.

Varje rad i `flights` har: `flight`, `codeshares`, `airline`, `time`, `new_time`, `scheduled`, `expected`, `airport_sv`, `airport_en`, `iata`, `gate`, `terminal`, `belt`, `status_sv`, `status_en`, `status_code` och `category` (`scheduled`, `gate_open`, `go_to_gate`, `boarding`, `final_call`, `gate_closed`, `delayed`, `departed`, `landed`, `baggage`, `cancelled`, `diverted`). Flygraderna sparas inte i historikdatabasen.

## 6. FIDS-kortet

Kortet laddas automatiskt. Lägg till det från kortväljaren (**Swedavia FIDS**) eller i YAML:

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

## 7. Exempel på automation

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

## Licens

[CC BY-NC 4.0](LICENSE) – fri att använda, dela och bearbeta för icke-kommersiellt bruk, med angivande av upphovsperson.
