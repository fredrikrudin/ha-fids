# ha-fids – Swedavia API FIDS for Home Assistant

🇬🇧 **English** · 🇸🇪 [Svenska](README.sv.md)

Custom integration for Home Assistant that shows **departures**, **arrivals** and **security wait times** for Swedavia's airports, with a Lovelace card styled like a real airport display (FIDS = Flight Information Display System).

> [!IMPORTANT]
> **Not endorsed by Swedavia.** ha-fids is an independent hobby project. It is not developed, endorsed, sponsored or supported by Swedavia AB, and is not affiliated with Swedavia. It only reads Swedavia's public API with your own subscription key. See the [disclaimer](#disclaimer).

![The FIDS card](docs/card.png)

- ✈️ **Departures and arrivals** for any of Swedavia's ten airports (Arlanda, Landvetter, Bromma, Malmö, Luleå, Umeå, Åre Östersund, Visby, Kiruna, Ronneby).
- 🕐 **Security wait times** per checkpoint (Arlanda, Landvetter and Bromma), as sensors you can use in automations.
- 🖥️ **FIDS card** (`custom:swedavia-fids-card`) – bundled, no separate install. Swedish and English side by side, status colours, codeshares, delays with the new time, highlight your own flight. Adapts from a wall tablet down to a phone.
- 📉 **Stays within the free tier** – one fetch every 15 minutes by default; the settings show how many requests a month your choices use.
- 🔔 **Watch a flight** – tap a row on the card and get push notifications to your phone when the gate, time or status changes.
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
4. Install **Swedavia API FIDS** and restart Home Assistant.

### Option A2 – HACS (Home Assistant older than 2026.11)

1. Open **HACS** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/fredrikrudin/ha-fids` with type **Integration**.
3. Search for **Swedavia API FIDS**, click **Download** and restart Home Assistant.

### Option B – manual

1. Download the latest release (or clone the repository).
2. Copy `custom_components/swedavia_fids` to `<config>/custom_components/`.
3. Restart Home Assistant.

## 3. Setup guide

**Settings → Devices & services → Add integration → "Swedavia API FIDS"**

| Field | |
|---|---|
| Airport | One of Swedavia's ten airports. Add the integration again for more airports. |
| FlightInfo subscription key | Required. Tested with one request before the entry is created. |
| WaitTime subscription key | Optional. Only Arlanda, Landvetter and Bromma have wait times. |

If Swedavia later rejects the key, Home Assistant asks you for a new one (**Repairs**).

## 4. Settings

**Settings → Devices & services → Swedavia API FIDS → Configure**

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
| `sensor.swedavia_fids_arn_watched_flights` | Number of watched flights | `watches` (flight, time, gate, status, notify targets, events) |
| `sensor.swedavia_fids_arn_security_<checkpoint>` | Wait time in minutes (*unknown* during queue overflow) | `queue_name`, `terminal`, `fast_track`, `overflow` |

With Home Assistant in Swedish the entity IDs are `…_avgangar`, `…_ankomster` and `…_bevakade_flyg`. The card finds them either way.

Each row in `flights` has: `flight`, `codeshares`, `airline`, `time`, `new_time`, `scheduled`, `expected`, `airport_sv`, `airport_en`, `iata`, `gate`, `terminal`, `belt`, `status_sv`, `status_en`, `status_code` and `category` (`scheduled`, `gate_open`, `go_to_gate`, `boarding`, `final_call`, `gate_closed`, `delayed`, `departed`, `landed`, `baggage`, `cancelled`, `diverted`). The flight rows are not stored in the history database.

## 6. The FIDS card

The card is loaded automatically. Add it from the card picker (**Swedavia API FIDS**) or in YAML:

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

## 7. Watch a flight

Tap a row on the card. A panel opens with the flight's time, gate, status and airline, and **Watch this flight**:

![The flight panel](docs/panel.png)

1. **Send notifications to** – the notify services your Home Assistant has. Each phone or tablet with the Home Assistant app shows up as its own choice. *Home Assistant (notification in the UI)* shows the notification in Home Assistant itself.
2. **Notify when** – gate change, new time, boarding / final call, gate closed, cancelled / diverted, departed / landed, and baggage belt for arrivals.
3. Tap **Watch**. A confirmation arrives right away, so you can see the notification works.

Watched flights get a 🔔 on the board. Tap the row again to change the choices or **Stop watching**.

- **Checks every 5 minutes** from 3 hours before the flight until an hour after (otherwise the update interval you set). A watched flight costs at most about 70 extra requests.
- **Ends by itself** when the flight has departed, been cancelled, or (arrivals) when the baggage belt is known.
- **Survives restarts** – watched flights are saved.
- Notifications to the Home Assistant app replace each other, so you see the flight's latest news and not a pile.

### As services

The card uses two services that also work in automations and scripts:

```yaml
action: swedavia_fids.watch_flight
data:
  flight: SK 1417            # codeshare numbers work too
  notify:
    - mobile_app_my_phone
  events: [gate, new_time, boarding, cancelled]   # optional, all when left out
  airport: ARN               # only needed with several airports set up
```

```yaml
action: swedavia_fids.unwatch_flight
data:
  flight: SK 1417
```

Every change on a watched flight also fires the event `swedavia_fids_flight_update` (`airport`, `flight`, `direction`, `event`, `row`), for example to announce it on a speaker:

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
      media_player_entity_id: media_player.kitchen
      message: "Boarding for {{ trigger.event.data.flight }} at gate {{ trigger.event.data.row.gate }}"
```

## 8. Template example

Follow your own flight in a template sensor:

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

## Disclaimer

ha-fids is an independent, non-commercial hobby project.

- It is **not developed, endorsed, sponsored, supported or approved by Swedavia AB**, and is not affiliated with Swedavia in any way. "Swedavia" and the airport names are used only to describe where the data comes from.
- The data comes as is from Swedavia's public API, with no guarantee that it is correct, complete or up to date. **Always check the airline, the airport's own screens or [swedavia.se](https://www.swedavia.se) before you travel.** Notifications can be late or missed.
- You use the API with your own subscription key and under the terms of Swedavia's developer portal. You are responsible for your key and your use.
- The software is provided without warranty. The authors are not liable for missed flights, costs or other consequences of using it.

Questions about the integration go to [this repository's issues](https://github.com/fredrikrudin/ha-fids/issues), not to Swedavia.

## License

[CC BY-NC 4.0](LICENSE) – free to use, share and adapt for non-commercial purposes with attribution.
