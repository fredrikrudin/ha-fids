/*
 * Swedavia FIDS card – an airport departures/arrivals board for Home Assistant.
 * Part of ha-fids (https://github.com/fredrikrudin/ha-fids), CC BY-NC 4.0.
 *
 * type: custom:swedavia-fids-card
 * entity: sensor.swedavia_fids_arn_departures   # optional, first board found otherwise
 * rows: 10                                       # flights shown
 * language: both | sv | en | auto                # auto = Home Assistant's language
 * show_header: true
 * show_clock: true
 * show_wait_times: true                          # security queues, if the integration has them
 * hide_done: false                               # hide departed/landed flights
 * highlight: SK 1417, BA 771                     # flights to highlight
 * accent: "#FFC845"
 * title: ""                                      # replaces "Avgångar Departures"
 */
(() => {
  const VERSION = "1.0.1-beta";

  const TEXT = {
    departures: { sv: "Avgångar", en: "Departures" },
    arrivals: { sv: "Ankomster", en: "Arrivals" },
    time: { sv: "Tid", en: "Time" },
    new_time: { sv: "Ny tid", en: "New" },
    to: { sv: "Till", en: "Destination" },
    from: { sv: "Från", en: "Origin" },
    flight: { sv: "Flight", en: "Flight" },
    gate: { sv: "Gate", en: "Gate" },
    belt: { sv: "Band", en: "Belt" },
    status: { sv: "Status", en: "Status" },
    security: { sv: "Säkerhetskontroll", en: "Security wait time" },
    updated: { sv: "Uppdaterad", en: "Updated" },
    no_flights: { sv: "Inga flyg just nu", en: "No flights right now" },
    no_entity: {
      sv: "Ingen Swedavia FIDS-tavla hittades. Lägg till integrationen Swedavia FIDS eller ange entity.",
      en: "No Swedavia FIDS board found. Add the Swedavia FIDS integration or set entity.",
    },
    fetch_failed: { sv: "Senaste hämtningen misslyckades", en: "The last fetch failed" },
    queue_full: { sv: "Lång kö", en: "Long queue" },
  };
  const STATUS = {
    cancelled: { sv: "Inställt", en: "Cancelled" },
    diverted: { sv: "Omdirigerat", en: "Diverted" },
    departed: { sv: "Avgått", en: "Departed" },
    landed: { sv: "Landat", en: "Landed" },
    baggage: { sv: "Bagage på band", en: "Baggage on belt" },
    final_call: { sv: "Sista utrop", en: "Final call" },
    boarding: { sv: "Boarding", en: "Boarding" },
    gate_closed: { sv: "Gate stängd", en: "Gate closed" },
    go_to_gate: { sv: "Gå till gate", en: "Go to gate" },
    gate_open: { sv: "Gate öppen", en: "Gate open" },
    delayed: { sv: "Försenad", en: "Delayed" },
    scheduled: { sv: "", en: "" },
  };
  const DONE = new Set(["departed", "landed", "cancelled", "diverted"]);
  const RED = new Set(["cancelled", "diverted", "gate_closed"]);
  const ACCENT = new Set(["go_to_gate", "delayed", "final_call"]);

  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const norm = (s) => String(s ?? "").toUpperCase().replace(/\s+/g, "");
  const safeColor = (c) => (/^(#[0-9a-f]{3,8}|rgba?\([\d\s.,%]+\)|hsla?\([\d\s.,%deg]+\)|[a-z]+)$/i.test(String(c || "").trim()) ? c : "#FFC845");

  class SwedaviaFidsCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._key = "";
    }

    setConfig(config) {
      this._config = {
        rows: 10,
        language: "both",
        show_header: true,
        show_clock: true,
        show_wait_times: true,
        hide_done: false,
        accent: "#FFC845",
        ...config,
      };
      this._key = "";
      if (this._hass) this._render();
    }

    set hass(hass) {
      this._hass = hass;
      const entity = this._entityId();
      const st = entity ? hass.states[entity] : undefined;
      const waits = this._waitStates(st).map((w) => `${w.entity_id}:${w.state}`).join("|");
      const key = `${entity}|${st?.last_updated}|${waits}|${hass.language}`;
      if (key !== this._key) {
        this._key = key;
        this._render();
      }
    }

    connectedCallback() {
      this._timer = setInterval(() => this._tick(), 15000);
      this._swap = setInterval(() => {
        this._showEn = !this._showEn;
        this.shadowRoot.querySelector(".board")?.classList.toggle("show-en", this._showEn);
      }, 8000);
    }

    disconnectedCallback() {
      clearInterval(this._timer);
      clearInterval(this._swap);
    }

    getCardSize() {
      return Math.ceil((Number(this._config?.rows) || 10) / 1.5) + 3;
    }

    getGridOptions() {
      return { columns: 12, min_columns: 6, rows: "auto" };
    }

    static getStubConfig(hass) {
      const board = Object.values(hass?.states || {}).find((s) => s.attributes?.fids_type === "departures");
      return board ? { entity: board.entity_id, rows: 10 } : { rows: 10 };
    }

    static getConfigForm() {
      return {
        schema: [
          { name: "entity", selector: { entity: { filter: { integration: "swedavia_fids", domain: "sensor" } } } },
          {
            type: "grid",
            name: "",
            schema: [
              { name: "rows", selector: { number: { min: 1, max: 60, mode: "box" } } },
              {
                name: "language",
                selector: {
                  select: {
                    mode: "dropdown",
                    options: [
                      { value: "both", label: "Svenska + English" },
                      { value: "sv", label: "Svenska" },
                      { value: "en", label: "English" },
                      { value: "auto", label: "Home Assistant language" },
                    ],
                  },
                },
              },
            ],
          },
          { name: "title", selector: { text: {} } },
          { name: "highlight", selector: { text: {} } },
          {
            type: "grid",
            name: "",
            schema: [
              { name: "show_header", selector: { boolean: {} } },
              { name: "show_clock", selector: { boolean: {} } },
              { name: "show_wait_times", selector: { boolean: {} } },
              { name: "hide_done", selector: { boolean: {} } },
            ],
          },
          { name: "accent", selector: { text: {} } },
        ],
        computeLabel: (s) =>
          ({
            entity: "Board (departures or arrivals sensor)",
            rows: "Rows",
            language: "Language",
            title: "Title (optional)",
            highlight: "Highlight flights (comma separated, e.g. SK 1417)",
            show_header: "Header",
            show_clock: "Clock",
            show_wait_times: "Security wait times",
            hide_done: "Hide departed/landed",
            accent: "Accent colour (e.g. #FFC845)",
          })[s.name],
      };
    }

    // ---------- data ----------

    _entityId() {
      if (this._config?.entity) return this._config.entity;
      const board = Object.values(this._hass?.states || {}).find((s) => s.attributes?.fids_type === "departures");
      return board?.entity_id;
    }

    _waitStates(board) {
      if (!this._hass || !board || this._config?.show_wait_times === false) return [];
      const airport = board.attributes.airport;
      // Sorted by terminal and name, with Fast Track after the ordinary queue
      const key = (s) => {
        const name = String(s.attributes.queue_name || s.entity_id);
        const fast = s.attributes.fast_track || /fast\s*track/i.test(name);
        return `${name.replace(/\s*fast\s*track\s*/i, " ").trim()}|${fast ? 1 : 0}`;
      };
      return Object.values(this._hass.states)
        .filter((s) => s.attributes?.fids_type === "wait_time" && s.attributes.airport === airport && s.state !== "unavailable")
        .sort((a, b) => key(a).localeCompare(key(b), "sv", { numeric: true }));
    }

    _lang() {
      const l = this._config.language;
      if (l === "auto") return (this._hass?.language || "en").startsWith("sv") ? "sv" : "en";
      return l === "sv" || l === "en" ? l : "both";
    }

    // Two-language text: "Primary <span>secondary</span>"
    _t(pair, { upper = false } = {}) {
      const lang = this._lang();
      const f = (s) => esc(upper ? String(s).toUpperCase() : s);
      if (lang !== "both") return f(pair[lang]);
      if (!pair.en || pair.sv === pair.en) return f(pair.sv || pair.en);
      if (!pair.sv) return f(pair.en);
      return `${f(pair.sv)} <span class="second">${f(pair.en)}</span>`;
    }

    _statusText(row) {
      const fallback = STATUS[row.category] || STATUS.scheduled;
      const pair = { sv: row.status_sv || fallback.sv, en: row.status_en || fallback.en };
      const lang = this._lang();
      if (lang !== "both") return esc(pair[lang]);
      if (!pair.sv || !pair.en || pair.sv.toLowerCase() === pair.en.toLowerCase()) return esc(pair.sv || pair.en);
      // Both languages: they take turns, like a real airport board (see _tick).
      return `<span class="l-sv">${esc(pair.sv)}</span><span class="l-en">${esc(pair.en)}</span>`;
    }

    _now() {
      const tz = this._hass?.config?.time_zone;
      const d = new Date();
      const opts = { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: tz };
      const day = (loc) => d.toLocaleDateString(loc, { weekday: "short", day: "numeric", month: "short", timeZone: tz });
      return {
        time: d.toLocaleTimeString("sv-SE", opts),
        date: this._lang() === "both" ? `${day("sv-SE")} · ${day("en-GB")}` : day(this._lang() === "sv" ? "sv-SE" : "en-GB"),
      };
    }

    _tick() {
      const clock = this.shadowRoot.querySelector(".clock");
      if (!clock || !this._hass) return;
      const n = this._now();
      clock.querySelector(".time").textContent = n.time;
      clock.querySelector(".date").textContent = n.date;
    }

    // ---------- render ----------

    _render() {
      if (!this._config || !this._hass) return;
      const accent = safeColor(this._config.accent);
      const entity = this._entityId();
      const st = entity ? this._hass.states[entity] : undefined;
      const style = `<style>${CSS}</style>`;

      if (!st) {
        this.shadowRoot.innerHTML = `${style}<ha-card><div class="board" style="--accent:${esc(accent)}"><div class="empty">${this._t(TEXT.no_entity)}</div></div></ha-card>`;
        return;
      }

      const a = st.attributes;
      const arrivals = a.fids_type === "arrivals";
      const highlight = new Set(String(this._config.highlight || "").split(",").map(norm).filter(Boolean));
      let rows = Array.isArray(a.flights) ? a.flights : [];
      if (this._config.hide_done) rows = rows.filter((r) => !DONE.has(r.category));
      rows = rows.slice(0, Math.max(1, Number(this._config.rows) || 10));
      const useBelt = arrivals && rows.some((r) => r.belt);

      const title = this._config.title
        ? esc(this._config.title)
        : this._t(arrivals ? TEXT.arrivals : TEXT.departures);
      const n = this._now();
      const header = this._config.show_header === false ? "" : `
        <header>
          <div class="brand">
            <svg class="plane" viewBox="0 0 24 24" aria-hidden="true">${arrivals ? ICON_LAND : ICON_TAKEOFF}</svg>
            <div>
              <h1>${title}</h1>
              <div class="airport">${esc(String(a.airport_name || "").toUpperCase())}${a.airport ? ` · ${esc(a.airport)}` : ""}</div>
            </div>
          </div>
          ${this._config.show_clock === false ? "" : `<div class="clock"><div class="time">${esc(n.time)}</div><div class="date">${esc(n.date)}</div></div>`}
        </header>`;

      const th = (pair, cls) => `<th scope="col" class="${cls}">${this._t(pair, { upper: true })}</th>`;
      const body = rows.length
        ? rows.map((r) => this._row(r, useBelt, highlight)).join("")
        : `<tr><td colspan="6" class="none">${this._t(TEXT.no_flights)}</td></tr>`;

      const waits = this._waitStates(st);
      const waitHtml = waits.length ? `
        <div class="security">
          <div class="label">${this._lang() === "both" ? `<b>${esc(TEXT.security.sv)}</b><span>${esc(TEXT.security.en)}</span>` : `<b>${esc(TEXT.security[this._lang()])}</b>`}</div>
          <div class="queues">${waits.map((w) => this._queue(w)).join("")}</div>
        </div>` : "";

      const updated = a.last_success
        ? new Date(a.last_success).toLocaleTimeString("sv-SE", { hour: "2-digit", minute: "2-digit", timeZone: this._hass.config?.time_zone })
        : "–";
      const lang = this._lang() === "en" ? "en" : "sv";
      const err = a.last_error ? `<div class="error">⚠ ${esc(TEXT.fetch_failed[lang])}: ${esc(a.last_error)}</div>` : "";

      this.shadowRoot.innerHTML = `${style}
        <ha-card>
          <div class="board${this._showEn ? " show-en" : ""}" style="--accent:${esc(accent)}">
            ${header}
            <div class="wrap"><table>
              <thead><tr>
                ${th(TEXT.time, "c-time")}${th(this._lang() === "both" ? { sv: TEXT.new_time.sv } : TEXT.new_time, "c-new")}${th(arrivals ? TEXT.from : TEXT.to, "c-place")}
                ${th(TEXT.flight, "c-flight")}${th(useBelt ? TEXT.belt : TEXT.gate, "c-gate")}${th(TEXT.status, "c-status")}
              </tr></thead>
              <tbody>${body}</tbody>
            </table></div>
            <footer>
              ${waitHtml}
              <div class="meta">${err}<span>Swedavia API · ${esc(TEXT.updated[lang])} ${esc(updated)}</span></div>
            </footer>
          </div>
        </ha-card>`;
    }

    _row(r, useBelt, highlight) {
      const cat = r.category || "scheduled";
      const done = DONE.has(cat) && cat !== "cancelled";
      const late = r.new_time && !DONE.has(cat);
      const sv = String(r.airport_sv || ""), en = String(r.airport_en || "");
      const place = en && sv && en.toLowerCase().includes(sv.toLowerCase()) && this._lang() === "both"
        ? esc(en)
        : this._t({ sv, en });
      const shares = (r.codeshares || []).length ? ` <span class="share">· ${esc(r.codeshares.join(" · "))}</span>` : "";
      const statusCls = cat === "boarding" ? "st-board" : RED.has(cat) ? "st-red" : ACCENT.has(cat) ? "st-accent" : "st-plain";
      const mark = highlight.has(norm(r.flight)) || (r.codeshares || []).some((c) => highlight.has(norm(c)));
      const cls = [done ? "done" : "", cat === "cancelled" ? "cancelled" : "", mark ? "mark" : ""].join(" ").trim();
      return `<tr class="${cls}">
        <td class="c-time">${late ? `<span class="old">${esc(r.time)}</span><span class="nt">${esc(r.new_time)}</span>` : esc(r.time)}</td>
        <td class="c-new${late ? " late" : ""}">${esc(r.new_time || "")}</td>
        <th scope="row" class="c-place">${place}</th>
        <td class="c-flight">${esc(r.flight)}${shares}</td>
        <td class="c-gate">${esc((useBelt ? r.belt : r.gate) || (cat === "cancelled" ? "–" : ""))}</td>
        <td class="c-status ${statusCls}">${cat === "boarding" ? "● " : ""}${this._statusText(r)}</td>
      </tr>`;
    }

    _queue(w) {
      const a = w.attributes;
      const name = String(a.queue_name || w.attributes.friendly_name || "").replace(/^Security\s+/i, "");
      const lang = this._lang() === "en" ? "en" : "sv";
      const value = a.overflow
        ? `<span class="q-full">${esc(TEXT.queue_full[lang])}</span>`
        : `<span class="q-min">${esc(w.state === "unknown" ? "–" : w.state)}</span><span class="q-unit">min</span>`;
      const busy = a.overflow || Number(w.state) >= 15;
      return `<div class="queue${busy ? " busy" : ""}"><span class="q-name">${esc(name)}</span>${value}</div>`;
    }
  }

  const ICON_TAKEOFF =
    '<path d="M2 22h20"/><path d="M6.4 17.1 3 13.6l2-1 3 1.7 4-2.3-6-5 2.4-1.2 8 3.6 3.4-1.9a2 2 0 0 1 2 3.4l-12.3 7a2 2 0 0 1-2.1-.2z"/>';
  const ICON_LAND =
    '<path d="M2 22h20"/><path d="M3.8 9.4 5.6 9l3 3 4.2-1-4.4-6.7 2.6-.5 6.6 5.8 3.9-.9a2 2 0 0 1 .9 3.9L8.4 15.8a2 2 0 0 1-2-.6z"/>';

  const CSS = `
    :host { display: block; }
    ha-card { display: block; overflow: hidden; background: #0B1E3B; container-type: inline-size; }
    .board {
      background: #0B1E3B; color: #F4F6FA;
      font-family: "Barlow Semi Condensed", "Roboto Condensed", "Arial Narrow", system-ui, sans-serif;
      font-size: clamp(13px, 2.1cqi, 30px);
    }
    .l-en, .show-en .l-sv { display: none; }
    .show-en .l-en { display: inline; }
    header {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1em;
      padding: 0.9em 1.6em; background: #081830; border-bottom: 3px solid var(--accent);
    }
    .brand { display: flex; align-items: center; gap: 0.9em; min-width: 0; }
    .brand > div { min-width: 0; }
    .airport { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .plane { width: 2.1em; height: 2.1em; flex: none; fill: none; stroke: var(--accent); stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
    h1 { margin: 0; font-size: 1.85em; font-weight: 700; line-height: 1.05; }
    .second { font-weight: 400; color: #9AA8C1; }
    .airport { font-size: 0.8em; color: #9AA8C1; letter-spacing: 0.06em; }
    .clock { text-align: right; flex: none; }
    .clock .time { font-size: 2.1em; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; }
    .clock .date { font-size: 0.8em; color: #9AA8C1; }
    .wrap { padding: 0.3em 1.6em 0; }
    table { width: 100%; table-layout: fixed; border-collapse: separate; border-spacing: 0; }
    th, td { padding: 0.3em 0.4em; text-align: left; font-weight: 400; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    thead th { font-size: 0.66em; font-weight: 600; color: #9AA8C1; letter-spacing: 0.06em; padding: 0.7em 0.6em; border-bottom: 2px solid #2B4470; }
    thead th .second { font-weight: 400; }
    tbody td, tbody th { border-bottom: 1px solid #1C3259; }
    tbody tr:nth-child(even) td, tbody tr:nth-child(even) th { background: #0E2547; }
    tbody tr:last-child td, tbody tr:last-child th { border-bottom: none; }
    tbody th { font-weight: 600; }
    .c-time { width: 11%; font-variant-numeric: tabular-nums; }
    .c-new { width: 9%; font-variant-numeric: tabular-nums; }
    .c-place { width: 26%; }
    .c-flight { width: 20%; }
    .c-gate { width: 8%; font-weight: 600; }
    .c-status { width: 26%; font-weight: 600; }
    .share { font-size: 0.73em; color: #9AA8C1; }
    .old { text-decoration: line-through; color: #9AA8C1; }
    .nt { display: none; color: var(--accent); font-weight: 700; }
    .late { color: var(--accent); font-weight: 700; }
    .st-board { color: #6FE0A0; }
    .st-red { color: #FF8E80; }
    .st-accent { color: var(--accent); }
    .st-plain { color: #9AA8C1; font-weight: 400; }
    tr.done td, tr.done th, tr.done .second, tr.done .share, tr.done .c-status { color: #7F8DA8; font-weight: 400; }
    tr.cancelled td:not(.c-status), tr.cancelled th, tr.cancelled .second { color: #9AA8C1; }
    tr.cancelled .c-status { font-weight: 700; }
    tr.mark td, tr.mark th { background: color-mix(in srgb, var(--accent) 22%, #0B1E3B) !important; }
    .none, .empty { text-align: center; color: #9AA8C1; padding: 2em 1em; white-space: normal; }
    footer {
      display: flex; flex-wrap: wrap; align-items: center; gap: 0.8em 1.4em;
      margin-top: 0.4em; padding: 0.7em 1.6em; background: #081830; border-top: 2px solid #2B4470;
    }
    .security { display: flex; flex-wrap: wrap; align-items: center; gap: 0.6em 1.2em; flex: 1 1 auto; }
    .security .label { display: flex; flex-direction: column; line-height: 1.15; }
    .security .label b { font-size: 0.86em; }
    .security .label span { font-size: 0.66em; color: #9AA8C1; }
    .queues { display: flex; flex-wrap: wrap; gap: 0.5em; }
    .queue { display: flex; align-items: baseline; gap: 0.35em; padding: 0.25em 0.7em; border: 1px solid #2B4470; border-radius: 0.3em; }
    .queue.busy { border-color: var(--accent); }
    .queue.busy .q-min { color: var(--accent); }
    .q-name { font-size: 0.73em; color: #C9D2E3; }
    .q-min { font-size: 1.1em; font-weight: 700; font-variant-numeric: tabular-nums; }
    .q-unit { font-size: 0.66em; color: #9AA8C1; }
    .q-full { font-size: 0.8em; font-weight: 700; color: var(--accent); }
    .meta { margin-left: auto; text-align: right; font-size: 0.6em; color: #9AA8C1; display: flex; flex-direction: column; gap: 0.2em; }
    .error { color: #FF8E80; white-space: normal; }
    @container (max-width: 620px) {
      .board { font-size: 15px; }
      .c-new, .share, .clock .date { display: none; }
      header { padding: 0.8em 1em; }
      h1 { font-size: 1.5em; }
      .clock .time { font-size: 1.6em; }
      .wrap { padding: 0.3em 1em 0; }
  
      .c-time { width: 18%; }
      .old { display: none; }
      .nt { display: inline; }
      footer { padding: 0.7em 1em; }
      .c-place { width: 30%; } .c-flight { width: 18%; } .c-gate { width: 10%; } .c-status { width: 26%; }
      .queue { padding: 0.15em 0.5em; }
    }
    @container (max-width: 420px) {
      .c-gate { display: none; }
      .c-place { width: 33%; } .c-flight { width: 20%; } .c-status { width: 29%; }
      .second { display: none; }
    }
  `;

  if (!customElements.get("swedavia-fids-card")) {
    customElements.define("swedavia-fids-card", SwedaviaFidsCard);
    window.customCards = window.customCards || [];
    window.customCards.push({
      type: "swedavia-fids-card",
      name: "Swedavia FIDS",
      description: "Airport departures/arrivals board with security wait times (ha-fids).",
      preview: true,
      documentationURL: "https://github.com/fredrikrudin/ha-fids",
    });
    console.info(`%c SWEDAVIA-FIDS-CARD %c ${VERSION} `, "background:#0B1E3B;color:#FFC845;font-weight:700", "background:#FFC845;color:#0B1E3B");
  }
})();
