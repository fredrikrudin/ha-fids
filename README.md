# ha-fids – Swedavia FIDS for Home Assistant

🇬🇧 **English** · 🇸🇪 [Svenska](README.sv.md)

Custom integration for Home Assistant that shows **departures**, **arrivals** and **security wait times** for Swedavia's airports, with a Lovelace card styled like a real airport display (FIDS = Flight Information Display System).

> **Note:** This is an independent hobby project and not an official Swedavia product. It uses Swedavia's public API with your own subscription key.

![The FIDS card](docs/card.png)

- ✈️ **Departures and arrivals** for any of Swedavia's ten airports (Arlanda, Landvetter, Bromma, Malmö, Luleå, Umeå, Åre Östersund, Visby, Kiruna, Ronneby).
- 🕐 **Security wait times** per checkpoint (Arlanda, Landvetter and Bromma), as sensors you can use in automations.
- 🖥️ **FIDS card** (`custom:swedavia-fids-card`) – bundled, no separate install. Swedish and English side by side, status colours, codeshares, delays with the new time, highlight your own flight. Adapts from a wall tablet down to a phone.
- 📉 **Stays within the free tier** – one fetch every 15 minutes by default; the settings show how many requests a month your choices use.
- 🧭 **Setup guide** – choose the airport and paste your key. One entry per airport.
- 🌍 **English and Swedish** – the UI follows Home Assistant's language.

---

## 1. Get an API key (free)

1. Go to <https://apideveloper.swedavia.se/> and **Sign up**. Confirm your e-mail address.
2. Open **Products**, choose **FlightInfo** (the free tier) and click **Subscribe**.
3. Optional: do the same for **WaitTime** to get security wait times.
4. Open your **Profile** and copy the **primary key** of each subscription.

The free tier allows 10 000 requests a month per API.

## 2. Install the integration

### Option A – Marketplace (Home Assistant 2026.11 and later, recommended)

1. Go to **Settings → Marketplace**.
2. Select **Add from link** in the upper right corner.
3. Enter `fredrikrudin/ha-fids` and select **Add**. If asked for a type, choose **Integration**.
4. Install **Swedavia FIDS** and restart Home Assistant.

### Option A2 – HACS (Home Assistant older than 2026.11)

1. Open **HACS** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/fredrikrudin/ha-fids` with type **Integration**.
3. Search for **Swedavia FIDS**, click **Download** and restart Home Assistant.

### Option B – manual

1. Download the latest release (or clone the repository).
2. Copy `custom_components/swedavia_fids` to `<config>/custom_components/`.
3. Restart Home Assistant.

## 3. Setup guide

**Settings → Devices & services → Add integration → "Swedavia FIDS"**

| Field | |
|---|---|
| Airport | One of Swedavia's ten airports. Add the integration again for more airports. |
| FlightInfo subscription key | Required. Tested with one request before the entry is created. |
| WaitTime subscription key | Optional. Only Arlanda, Landvetter and Bromma have wait times. |

If Swedavia later rejects the key, Home Assistant asks you for a new one (**Repairs**).

## 4. Settings

**Settings → Devices & services → Swedavia FIDS → Configure**

| Setting | Default | |
|---|---|---|
| Update interval | 15 min | 5–120 minutes. Swedavia's own website updates every 5 minutes. |
| Max flights per board | 20 | 5–60. |
| Keep departed/landed flights for | 20 min | How long a flight stays on the board after it left or landed. |
| Fetch arrivals | on | Off halves the FlightInfo requests. |
| WaitTime subscription key | – | Add, change or remove it here. |

From 20:00 the next day's flights are fetched too, so the board doesn't run empty around midnight.

**Requests a month** (shown in the settings form):

| Interval | Departures only | Departures + arrivals | WaitTime |
|---|---|---|---|
| 5 min | ~10 200 ⚠ | ~20 400 ⚠ | ~8 800 |
| 10 min | ~5 100 | ~10 200 ⚠ | ~4 400 |
| **15 min** | **~3 400** | **~6 800** | **~2 900** |
| 30 min | ~1 700 | ~3 400 | ~1 500 |

⚠ = over the free tier of 10 000 requests a month.

## 5. Entities

Per airport (here Arlanda, `arn`):

| Entity | State | Attributes |
|---|---|---|
| `sensor.swedavia_fids_arn_departures` | Number of flights on the board | `flights` (the rows), `airport`, `last_success`, `last_error` |
| `sensor.swedavia_fids_arn_arrivals` | Number of flights on the board | as above |
| `sensor.swedavia_fids_arn_security_<checkpoint>` | Wait time in minutes (*unknown* during queue overflow) | `queue_name`, `terminal`, `fast_track`, `overflow` |

With Home Assistant in Swedish the entity IDs are `…_avgangar` and `…_ankomster`. The card finds them either way.

Each row in `flights` has: `flight`, `codeshares`, `airline`, `time`, `new_time`, `scheduled`, `expected`, `airport_sv`, `airport_en`, `iata`, `gate`, `terminal`, `belt`, `status_sv`, `status_en`, `status_code` and `category` (`scheduled`, `gate_open`, `go_to_gate`, `boarding`, `final_call`, `gate_closed`, `delayed`, `departed`, `landed`, `baggage`, `cancelled`, `diverted`). The flight rows are not stored in the history database.

## 6. The FIDS card

The card is loaded automatically. Add it from the card picker (**Swedavia FIDS**) or in YAML:

```yaml
type: custom:swedavia-fids-card
entity: sensor.swedavia_fids_arn_departures
rows: 10
highlight: SK 1417
```

| Option | Default | |
|---|---|---|
| `entity` | first departures board | A departures or arrivals sensor from the integration. |
| `rows` | 10 | Flights shown. |
| `language` | `both` | `both` (Swedish and English; the status alternates every 8 s), `sv`, `en` or `auto` (Home Assistant's language). |
| `show_header` | `true` | Title, airport and clock. |
| `show_clock` | `true` | |
| `show_wait_times` | `true` | Security queues for the same airport, if you added a WaitTime key. |
| `hide_done` | `false` | Hide departed and landed flights. |
| `highlight` | – | Flight numbers to highlight, comma separated (`SK 1417, BA 771`). Codeshare numbers work too. |
| `accent` | `#FFC845` | Accent colour. |
| `title` | – | Replaces "Avgångar Departures". |

## 7. Automation example

Notify when your flight gets a new time:

```yaml
template:
  - sensor:
      - name: "My flight"
        state: >
          {% set f = state_attr('sensor.swedavia_fids_arn_departures', 'flights')
                     | selectattr('flight', 'eq', 'SK 1417') | first %}
          {{ f.new_time or f.time if f else 'unknown' }}
        attributes:
          gate: >
            {% set f = state_attr('sensor.swedavia_fids_arn_departures', 'flights')
                       | selectattr('flight', 'eq', 'SK 1417') | first %}
            {{ f.gate if f else '' }}
```

## Troubleshooting

- **"Swedavia rejected the key"** – check that you subscribe to the product (FlightInfo or WaitTime) and copied the *primary key* from your profile.
- **Empty or odd board** – download diagnostics (**⋮ → Download diagnostics** on the integration). It shows the latest rows and errors, with the keys removed. Please attach it to an issue.

## License

[CC BY-NC 4.0](LICENSE) – free to use, share and adapt for non-commercial purposes with attribution.
