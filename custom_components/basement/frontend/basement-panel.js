// SPDX-License-Identifier: Apache-2.0
// Sidebar panel of Basement OS. No build step and no dependencies.

const DE = {
  "Apps": "Apps", "Store": "Store", "Backups": "Backups", "System": "System",
  "No apps installed yet.": "Noch keine Apps installiert.", "Open store": "Store öffnen", "Search": "Suchen",
  "Running": "Läuft", "Stopped": "Gestoppt", "Error": "Fehler", "Installed": "Installiert", "Not supported": "Nicht unterstützt",
  "GPU recommended": "GPU empfohlen", "Update available": "Update verfügbar", "Install": "Installieren", "Uninstall": "Deinstallieren",
  "Start": "Starten", "Stop": "Stoppen", "Restart": "Neu starten", "Update to {0}": "Auf {0} aktualisieren", "Rebuild": "Neu bauen",
  "Open": "Öffnen", "Back up": "Sichern", "Info": "Info", "Configuration": "Konfiguration", "Log": "Protokoll",
  "Documentation": "Dokumentation", "Start on boot": "Beim Hochfahren starten", "Restart after a crash": "Nach Absturz neu starten",
  "Update automatically": "Automatisch aktualisieren", "Show in sidebar": "In der Seitenleiste anzeigen",
  "No GPU": "Keine GPU", "Automatic": "Automatisch", "Options": "Optionen", "Ports": "Ports", "Save": "Speichern",
  "Reset": "Zurücksetzen", "Saved": "Gespeichert", "Restart the app to apply the changes.": "Starte die App neu, um die Änderungen zu übernehmen.",
  "disabled": "deaktiviert", "This app has no options.": "Diese App hat keine Optionen.", "Refresh": "Aktualisieren",
  "Repositories": "Repositorys", "Add": "Hinzufügen", "Remove": "Entfernen", "Address of a repository": "Adresse eines Repositorys",
  "Only add repositories you trust. Their apps run on your host.": "Füge nur Repositorys hinzu, denen du vertraust. Ihre Apps laufen auf deinem Host.",
  "Remove {0} and all its data?": "{0} mit allen Daten entfernen?", "Download": "Herunterladen", "Restore": "Wiederherstellen",
  "Delete": "Löschen", "No backups yet. Create one on the page of an app.": "Noch keine Backups. Auf der Seite einer App lässt sich eines anlegen.",
  "Restore {0}? This replaces the current data of the app.": "{0} wiederherstellen? Das ersetzt die aktuellen Daten der App.",
  "Delete {0}?": "{0} löschen?", "Host": "Host", "Version": "Version", "Address": "Adresse", "Processor": "Prozessor", "Memory": "Arbeitsspeicher",
  "Temperature": "Temperatur", "Power": "Leistung", "Fan": "Lüfter", "Drives": "Laufwerke", "Network": "Netzwerk",
  "{0} received, {1} sent": "{0} empfangen, {1} gesendet", "{0} read, {1} written": "{0} gelesen, {1} geschrieben",
  "Free disk space": "Freier Speicherplatz", "Uptime": "Laufzeit", "Graphics processors": "Grafikprozessoren",
  "No supported GPU found.": "Keine unterstützte GPU gefunden.", "Home Assistant OS": "Home Assistant OS", "CPU cores": "CPU-Kerne",
  "Memory in MiB": "Arbeitsspeicher in MiB", "USB devices": "USB-Geräte", "Pass on radio sticks and Bluetooth automatically": "Funksticks und Bluetooth automatisch durchreichen",
  "Restart virtual machine": "Virtuelle Maschine neu starten", "Restart host": "Host neu starten", "Shut down host": "Host herunterfahren",
  "Home Assistant will not be reachable for a few minutes. Continue?": "Home Assistant ist einige Minuten nicht erreichbar. Fortfahren?",
  "The host stays off until you switch it on again. Continue?": "Der Host bleibt aus, bis du ihn wieder einschaltest. Fortfahren?",
  "The changes apply after a restart of the virtual machine.": "Die Änderungen gelten nach einem Neustart der virtuellen Maschine.",
  "Check for updates": "Nach Updates suchen", "Install update {0}": "Update {0} installieren", "Installing update": "Update wird installiert",
  "Restart to finish the update": "Neu starten, um das Update abzuschließen", "SSH access": "SSH-Zugang",
  "One public key per line. An empty field closes the access.": "Ein öffentlicher Schlüssel pro Zeile. Ein leeres Feld schließt den Zugang.",
  "{0} keys are stored. Saving replaces them.": "{0} Schlüssel sind hinterlegt. Speichern ersetzt sie.",
  "Logs": "Protokolle", "The app is not running.": "Die App läuft nicht.", "Loading": "Wird geladen", "Back": "Zurück", "Load": "Auslastung",
  "No entries.": "Keine Einträge.", "Website": "Website", "Version history": "Versionsverlauf",
  "Home Assistant is running.": "Home Assistant läuft.",
  "The update server did not answer or offers no release yet.": "Der Update-Server antwortet nicht oder bietet noch kein Release an.",
  "This build has no update key, so it cannot verify updates.": "Dieses System enthält keinen Update-Schlüssel und kann Updates daher nicht prüfen.",
  "install": "Wird installiert", "uninstall": "Wird deinstalliert", "start": "Wird gestartet", "stop": "Wird gestoppt", "restart": "Wird neu gestartet",
  "update": "Wird aktualisiert", "rebuild": "Wird gebaut", "backup": "Wird gesichert", "restore": "Wird wiederhergestellt",
};
const EN = {
  install: "Installing", uninstall: "Uninstalling", start: "Starting", stop: "Stopping", restart: "Restarting",
  update: "Updating", rebuild: "Building", backup: "Backing up", restore: "Restoring",
};

const STYLE = `
:host{display:flex;flex-direction:column;height:100%;background:var(--primary-background-color);color:var(--primary-text-color);font-family:var(--ha-font-family-body,Roboto,sans-serif);font-size:14px;line-height:1.5}
*{box-sizing:border-box}a{color:var(--primary-color)}a.btn.main{color:var(--text-primary-color,#fff)}
header{display:flex;align-items:center;gap:4px;min-height:var(--header-height,56px);padding:0 12px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff);flex:none}
header h1{font-size:20px;font-weight:400;margin:0 12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
nav{display:flex;overflow-x:auto;margin-left:auto}
nav button,header .back{background:none;border:0;color:inherit;font:inherit;padding:0 14px;height:48px;cursor:pointer;opacity:.75;border-bottom:2px solid transparent}
header .back{font-size:22px;padding:0 8px}
nav button[aria-current]{opacity:1;border-color:currentColor}
main{flex:1;overflow:auto;padding:16px}
main>div{max-width:1040px;margin:0 auto}
iframe{flex:1;border:0;width:100%;background:var(--card-background-color)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px}
.card{background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--divider-color);border-radius:var(--ha-card-border-radius,12px);padding:16px;margin-bottom:12px}
.grid .card{margin:0;text-align:left;font:inherit;color:inherit;display:flex;gap:12px;cursor:pointer;width:100%}
.grid .card:hover{border-color:var(--primary-color)}
.grid .blocked{opacity:.55}
.card h2{font-size:18px;font-weight:500;margin:0 0 8px}
.card h3{font-size:15px;font-weight:500;margin:0}
.icon{width:40px;height:40px;flex:none;object-fit:contain;border-radius:8px}
.noicon{background:var(--primary-color);color:#fff;display:grid;place-items:center;font-size:18px}
.muted{color:var(--secondary-text-color)}
.desc{margin:2px 0 6px;color:var(--secondary-text-color);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.chip{display:inline-block;font-size:12px;border-radius:10px;padding:0 8px;margin:0 4px 2px 0;border:1px solid var(--divider-color)}
.chip.started{color:var(--success-color,#43a047);border-color:currentColor}.chip.error{color:var(--error-color);border-color:currentColor}
.chip.new{color:var(--primary-color);border-color:currentColor}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.row.end{justify-content:flex-end;margin-top:12px}
.btn{font:inherit;font-weight:500;border-radius:18px;height:36px;padding:0 16px;border:1px solid var(--divider-color);background:none;color:var(--primary-color);cursor:pointer}
.btn.main{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:transparent}
.btn.danger{color:var(--error-color)}.btn:disabled{opacity:.45;cursor:default}
.field{margin:12px 0}.field>label,.toggle span{display:block;font-weight:500}.field small{display:block;color:var(--secondary-text-color)}
input:not([type=checkbox]),select,textarea{width:100%;font:inherit;color:inherit;background:var(--input-fill-color,var(--secondary-background-color));border:1px solid var(--divider-color);border-radius:6px;padding:8px 10px;margin-top:4px}
select option{color:#000;background:#fff}
textarea{font-family:var(--ha-font-family-code,monospace);min-height:84px}
.toggle{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:8px 0;cursor:pointer}.toggle small{color:var(--secondary-text-color)}
input[type=checkbox]{width:20px;height:20px;accent-color:var(--primary-color);flex:none}
fieldset{border:1px solid var(--divider-color);border-radius:8px;margin:12px 0;padding:4px 12px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.5 var(--ha-font-family-code,monospace);margin:0;max-height:65vh;overflow:auto}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 12px 6px 0;border-bottom:1px solid var(--divider-color);vertical-align:top}th{font-weight:400;color:var(--secondary-text-color)}
.note{border-left:4px solid var(--warning-color,#ffa600);padding:8px 12px;margin:0 0 12px;background:var(--card-background-color)}.note.error{border-color:var(--error-color)}
.bar{height:4px;border-radius:2px;background:var(--divider-color);overflow:hidden;margin-top:6px}.bar i{display:block;height:100%;background:var(--primary-color)}
.tabs{display:flex;gap:4px;margin-bottom:12px;overflow-x:auto}.tabs button{background:none;border:0;border-bottom:2px solid transparent;font:inherit;color:inherit;padding:8px 14px;cursor:pointer}.tabs button[aria-current]{border-color:var(--primary-color);color:var(--primary-color)}
#toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#323232;color:#fff;border-radius:6px;padding:10px 18px;max-width:90vw}#toast:empty{display:none}
`;

/** Create an element. Text always goes in as text, never as HTML: names and logs come from third parties. */
function h(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (key in element && typeof value !== "string") element[key] = value;
    else element.setAttribute(key, value === true ? "" : value);
  }
  element.append(...children.flat(Infinity).filter((child) => child !== null && child !== undefined && child !== false));
  return element;
}

const safeUrl = (url) => (/^https?:\/\//i.test(url || "") ? url : null);

class BasementPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._icons = new Map();
    this._section = "apps";
    this._slug = null;
    this._tab = "info";
    this._query = "";
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (this._menu) this._menu.hass = hass;
    if (first) this._begin();
  }

  set narrow(value) {
    this._narrow = value;
    if (this._menu) this._menu.narrow = value;
  }

  set panel(panel) {
    this._app = panel?.config?.app;
    this._begin();
  }

  set route(route) {
    const [section, slug] = (route?.path || "").split("/").filter(Boolean);
    const key = `${section || "apps"}/${slug || ""}`;
    if (key === this._routeKey) return;
    this._routeKey = key;
    this._section = section === "app" ? "apps" : section || "apps";
    this._slug = section === "app" ? slug : null;
    this._tab = "info";
    if (this._started && !this._app) this._load();
  }

  connectedCallback() {
    this._begin();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._started = false;
  }

  _begin() {
    // hass and panel arrive one after the other, so wait for both.
    if (this._started || !this._hass || !this.isConnected || this._app === undefined && !this._routeKey) return;
    this._started = true;
    this.shadowRoot.replaceChildren(h("style", {}, STYLE));
    if (this._app) {
      this._showIngress(this._app, false);
      return;
    }
    this._load();
    this._timer = setInterval(() => this._poll(), 3000);
  }

  t(text, ...values) {
    const german = (this._hass.language || "").startsWith("de");
    return values.reduce((result, value, i) => result.replace(`{${i}}`, value), (german ? DE[text] : EN[text]) ?? text);
  }

  async _fetch(path, init) {
    const response = await this._hass.fetchWithAuth(path, init);
    if (!response.ok) {
      const text = await response.text();
      let message = text;
      try {
        const data = JSON.parse(text);
        message = data.error || data.message || text;
      } catch (_) { /* plain text */ }
      throw new Error(message || `HTTP ${response.status}`);
    }
    return response;
  }

  async api(path, data, method = data === undefined ? "GET" : "POST") {
    const body = data === undefined || method === "DELETE" ? undefined : JSON.stringify(data);
    const response = await this._fetch(`/api/basement/agent/${path}`, { method, body });
    return response.headers.get("content-type")?.includes("json") ? response.json() : response.text();
  }

  toast(text) {
    this.shadowRoot.getElementById("toast")?.remove();
    const element = h("div", { id: "toast", role: "status" }, text);
    this.shadowRoot.append(element);
    setTimeout(() => element.remove(), 5000);
  }

  /** Wrap an action: report errors, then refresh. */
  run(action) {
    return async (event) => {
      const button = event?.currentTarget;
      if (button) button.disabled = true;
      try {
        await action();
      } catch (error) {
        this.toast(error.message);
      }
      if (button) button.disabled = false;
    };
  }

  go(path) {
    history.pushState(null, "", `/basement/${path}`);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  // Loading
  async _load() {
    clearInterval(this._ingressTimer);
    const key = this._routeKey;
    try {
      this._state = await this.api("state");
      if (this._slug) this._details = await this.api(`apps/${this._slug}`);
      else if (this._section === "store") this._store = await this.api("store");
      else if (this._section === "backups") this._backups = (await this.api("backups")).backups;
      else if (this._section === "system") this._vm = await this.api("vm");
      this._error = null;
    } catch (error) {
      this._error = error.message;
    }
    if (key === this._routeKey) this._render();
  }

  async _poll() {
    if (document.hidden || this._ingress || !this._started) return;
    const key = this._routeKey;
    try {
      const state = await this.api("state");
      const app = this._slug && state.apps.find((a) => a.slug === this._slug);
      const before = this._slug && this._state?.apps.find((a) => a.slug === this._slug);
      const fingerprint = (a) => JSON.stringify([a?.state, a?.version, a?.version_latest, a?.job, a?.error, state.errors[this._slug], state.jobs[this._slug]]);
      const changed = this._error
        || (this._slug ? this._fingerprint !== fingerprint(app) : this._section === "apps" && JSON.stringify(state.apps) !== JSON.stringify(this._state?.apps));
      const loaded = this._fingerprint !== undefined;
      this._fingerprint = this._slug ? fingerprint(app) : undefined;
      const host = JSON.stringify(state.host.update) !== JSON.stringify(this._state?.host.update);
      this._state = state;
      if (key !== this._routeKey) return;
      if (this._slug && (changed && loaded || !!app !== !!before)) {
        this._details = await this.api(`apps/${this._slug}`);
        // Keep what the user is typing.
        if (this._tab === "info" || !!app !== !!before) this._render();
      } else if (this._error || !this._slug && (changed || this._section === "system" && host)) {
        if (this._error) await this._load();
        else this._render();
      }
    } catch (error) {
      // The host is restarting. Keep the page and try again.
    }
  }

  // Frame
  _render() {
    this._ingress = false;
    const root = this.shadowRoot;
    const old = root.querySelector("main");
    const same = old && this._renderedKey === this._routeKey;
    const scroll = same ? old.scrollTop : 0;
    const focus = same && root.activeElement?.id;
    this._renderedKey = this._routeKey;
    const content = h("div");
    if (this._error) {
      content.append(h("div", { class: "note error" }, this._error));
    } else {
      const page = this._slug ? this._pageApp() : this[`_page_${this._section}`]?.() ?? this._page_apps();
      content.append(...[page].flat().filter(Boolean));
    }
    const main = h("main", {}, content);
    root.replaceChildren(h("style", {}, STYLE), this._header(this._slug && this._details ? this._details.name : "Basement"), main);
    main.scrollTop = scroll;
    if (focus) {
      const element = root.getElementById(focus);
      element?.focus();
      if (element?.setSelectionRange && element.type === "search") element.setSelectionRange(element.value.length, element.value.length);
    }
  }

  _header(title, back = this._slug ? () => this.go("apps") : null, tabs = !this._slug) {
    this._menu = document.createElement("ha-menu-button");
    this._menu.hass = this._hass;
    this._menu.narrow = this._narrow;
    const sections = { apps: "Apps", store: "Store", backups: "Backups", system: "System" };
    return h("header", {}, this._menu,
      back && h("button", { class: "back", "aria-label": this.t("Back"), onclick: back }, "←"),
      h("h1", {}, title),
      tabs && h("nav", {}, Object.entries(sections).map(([id, label]) =>
        h("button", { "aria-current": this._section === id ? "page" : null, onclick: () => this.go(id) }, this.t(label)))));
  }

  _icon(app) {
    if (!app.icon) return h("div", { class: "icon noicon", "aria-hidden": "true" }, app.name.slice(0, 1).toUpperCase());
    const image = h("img", { class: "icon", alt: "" });
    if (!this._icons.has(app.slug)) {
      this._icons.set(app.slug, this._fetch(`/api/basement/agent/apps/${app.slug}/icon`)
        .then((response) => response.blob()).then((blob) => URL.createObjectURL(blob)).catch(() => null));
    }
    this._icons.get(app.slug).then((url) => url && (image.src = url));
    return image;
  }

  _job(app) {
    if (!app.job) return null;
    const percent = app.job.progress;
    return h("div", {}, `${this.t(app.job.action)}${percent == null ? "" : ` ${percent} %`}`,
      h("div", { class: "bar" }, h("i", { style: `width:${percent ?? 30}%` })));
  }

  _stateChip(app) {
    const label = { started: "Running", stopped: "Stopped", error: "Error" }[app.state];
    return label && h("span", { class: `chip ${app.state}` }, this.t(label));
  }

  _appCard(app, store) {
    return h("button", { class: `card ${app.blocked && !app.installed ? "blocked" : ""}`, onclick: () => this.go(`app/${app.slug}`) },
      this._icon(app),
      h("div", { style: "min-width:0;flex:1" }, h("h3", {}, app.name), h("div", { class: "desc" }, app.description),
        store ? app.installed && h("span", { class: "chip started" }, this.t("Installed")) : this._stateChip(app),
        store && app.gpu_recommended && h("span", { class: "chip new" }, this.t("GPU recommended")),
        store && app.blocked && h("span", { class: "chip" }, this.t("Not supported")),
        app.update_available && h("span", { class: "chip new" }, this.t("Update available")),
        this._job(app)));
  }

  // Pages
  _page_apps() {
    const apps = [...this._state.apps].sort((a, b) => a.name.localeCompare(b.name));
    if (!apps.length) {
      return h("div", { class: "card" }, h("p", {}, this.t("No apps installed yet.")),
        h("button", { class: "btn main", onclick: () => this.go("store") }, this.t("Open store")));
    }
    return h("div", { class: "grid" }, apps.map((app) => this._appCard(app, false)));
  }

  _page_store() {
    if (!this._store) return h("p", {}, this.t("Loading"));
    const list = h("div");
    const fill = () => {
      const words = this._query.toLowerCase().split(/\s+/).filter(Boolean);
      list.replaceChildren(...this._store.repositories.map((repository) => {
        const apps = this._store.apps
          .filter((app) => app.repository === repository.slug)
          .filter((app) => words.every((word) => `${app.name} ${app.description}`.toLowerCase().includes(word)))
          .sort((a, b) => a.blocked - b.blocked || a.name.localeCompare(b.name));
        return apps.length ? h("section", {}, h("h2", { style: "font-weight:400;font-size:20px" }, repository.name),
          h("div", { class: "grid" }, apps.map((app) => this._appCard(app, true)))) : null;
      }).filter(Boolean));
    };
    fill();
    const url = h("input", { type: "url", placeholder: "https://github.com/…", "aria-label": this.t("Address of a repository") });
    const reload = async () => this._load();
    return [
      h("div", { class: "row" },
        h("input", { id: "search", type: "search", value: this._query, placeholder: this.t("Search"), "aria-label": this.t("Search"), style: "flex:1",
          oninput: (event) => { this._query = event.target.value; fill(); } }),
        h("button", { class: "btn", onclick: this.run(async () => { await this.api("store/refresh", {}); await reload(); }) }, this.t("Refresh"))),
      list,
      h("div", { class: "card", style: "margin-top:24px" }, h("h2", {}, this.t("Repositories")),
        h("p", { class: "muted" }, this.t("Only add repositories you trust. Their apps run on your host.")),
        h("table", {}, this._store.repositories.map((repository) => h("tr", {},
          h("td", {}, repository.name, h("div", { class: "muted" }, repository.url), repository.error && h("div", { class: "chip error" }, repository.error)),
          h("td", { style: "text-align:right" }, h("button", { class: "btn danger",
            onclick: this.run(async () => { await this.api(`repositories/${repository.slug}`, {}, "DELETE"); await reload(); }) }, this.t("Remove")))))),
        h("div", { class: "row", style: "flex-wrap:nowrap;margin-top:12px" }, url,
          h("button", { class: "btn main", onclick: this.run(async () => { await this.api("repositories", { url: url.value.trim() }); await reload(); }) }, this.t("Add")))),
    ];
  }

  _page_backups() {
    if (!this._backups?.length) return h("div", { class: "card" }, this.t("No backups yet. Create one on the page of an app."));
    const size = (bytes) => `${(bytes / 1e6).toLocaleString(this._hass.language, { maximumFractionDigits: 1 })} MB`;
    return h("div", { class: "card" }, h("table", {}, this._backups.map((backup) => h("tr", {},
      h("td", {}, backup.id, h("div", { class: "muted" }, `${new Date(backup.date).toLocaleString(this._hass.language)}, ${size(backup.size)}`)),
      h("td", {}, h("div", { class: "row", style: "justify-content:flex-end" },
        h("button", { class: "btn", onclick: this.run(() => this._download(backup.id)) }, this.t("Download")),
        h("button", { class: "btn", onclick: this.run(async () => {
          if (!confirm(this.t("Restore {0}? This replaces the current data of the app.", backup.id))) return;
          await this.api(`backups/${backup.id}/restore`, {});
          this.go("apps");
        }) }, this.t("Restore")),
        h("button", { class: "btn danger", onclick: this.run(async () => {
          if (!confirm(this.t("Delete {0}?", backup.id))) return;
          await this.api(`backups/${backup.id}`, {}, "DELETE");
          await this._load();
        }) }, this.t("Delete"))))))));
  }

  async _download(id) {
    // A signed address lets the browser stream the file to the disk.
    const { path } = await this._hass.callWS({ type: "auth/sign_path", path: `/api/basement/agent/backups/${id}`, expires: 60 });
    h("a", { href: path, download: id }).click();
  }

  _page_system() {
    const { host, gpus, status } = this._state;
    const number = (value, digits = 0) => (value ?? 0).toLocaleString(this._hass.language, { maximumFractionDigits: digits });
    const gib = (bytes) => `${number(bytes / 2 ** 30, 1)} GiB`;
    const rate = (bytes) => `${number((bytes ?? 0) / 1e6, 1)} MB/s`;
    // Values that the hardware does not report are left out.
    const measured = (data) => [
      data.temperature != null && [this.t("Temperature"), `${number(data.temperature)} °C`],
      data.power != null && [this.t("Power"), `${number(data.power)} W`],
      data.fan != null && [this.t("Fan"), `${number(data.fan)} %`],
    ];
    const rows = (items) => h("table", {}, items.filter(Boolean).map(([name, value]) => h("tr", {}, h("th", {}, name), h("td", {}, value))));
    const power = (action, question) => this.run(async () => {
      if (confirm(this.t(question))) await this.api(action, {});
    });
    const offline = "Home Assistant will not be reachable for a few minutes. Continue?";
    const update = host.update;
    const keys = h("textarea", { "aria-label": this.t("SSH access"), placeholder: "ssh-ed25519 AAAA…" });
    const log = h("pre");
    const unit = h("select", { "aria-label": this.t("Logs"), onchange: () => showLog() },
      [["agent", "Basement"], ["vm", "Home Assistant OS"], ["setup", "Setup"], ["docker", "Docker"]].map(([id, name]) => h("option", { value: id }, name)));
    const showLog = this.run(async () => {
      log.textContent = (await this.api(`host/logs?unit=${unit.value}`)) || this.t("No entries.");
      log.scrollTop = log.scrollHeight;
    });
    return [
      update.error && h("div", { class: "note" }, this.t(update.error)),
      h("div", { class: "card" }, h("h2", {}, this.t("Host")), rows([
        [this.t("Version"), `${host.os}, Linux ${host.kernel}`], [this.t("Address"), host.ip || "–"],
        [this.t("Processor"), `${host.cpu ? `${host.cpu.name}, ` : ""}${host.cpu_count} × CPU`],
        [this.t("Load"), `${number(host.cpu_percent)} %`], ...measured(host.cpu || {}),
        [this.t("Memory"), `${gib(host.memory_used)} / ${gib(host.memory_total)}`],
        [this.t("Free disk space"), `${number(host.disk_free, 1)} / ${number(host.disk_total, 1)} GiB`],
        host.network?.received != null && [this.t("Network"), this.t("{0} received, {1} sent", rate(host.network.received), rate(host.network.sent))],
        [this.t("Uptime"), `${number(host.uptime / 3600, 1)} h`],
      ]), h("div", { class: "row end" },
        update.installing ? h("span", {}, this.t("Installing update"))
          : update.ready ? h("button", { class: "btn main", onclick: power("host/reboot", offline) }, this.t("Restart to finish the update"))
            : update.latest !== host.version ? h("button", { class: "btn main", onclick: this.run(() => this.api("host/update", {})) }, this.t("Install update {0}", update.latest))
              : h("button", { class: "btn", onclick: this.run(async () => { await this.api("host/check_update", {}); await this._load(); }) }, this.t("Check for updates")),
        h("button", { class: "btn", onclick: power("host/reboot", offline) }, this.t("Restart host")),
        h("button", { class: "btn danger", onclick: power("host/poweroff", "The host stays off until you switch it on again. Continue?") }, this.t("Shut down host")))),
      h("div", { class: "card" }, h("h2", {}, this.t("Graphics processors")), gpus.length ? gpus.map((gpu) => h("div", {},
        h("h3", {}, gpu.name), gpu.usable ? rows([
          [this.t("Load"), gpu.load == null ? "–" : `${number(gpu.load)} %`],
          [this.t("Memory"), gpu.memory_total ? `${gib(gpu.memory_used)} / ${gib(gpu.memory_total)}` : "–"], ...measured(gpu),
        ]) : h("div", { class: "note error" }, gpu.problem))) : this.t("No supported GPU found.")),
      host.drives?.length > 0 && h("div", { class: "card" }, h("h2", {}, this.t("Drives")), host.drives.map((drive) => h("div", {},
        h("h3", {}, `${drive.name}, ${number(drive.size / 1e9)} GB`), rows([...measured(drive),
          drive.read != null && [this.t("Load"), this.t("{0} read, {1} written", rate(drive.read), rate(drive.written))]])))),
      this._vm && this._vmCard(status, power, offline),
      h("div", { class: "card" }, h("h2", {}, this.t("SSH access")),
        h("p", { class: "muted" }, this.t("One public key per line. An empty field closes the access."), " ",
          host.ssh_keys ? this.t("{0} keys are stored. Saving replaces them.", host.ssh_keys) : ""), keys,
        h("div", { class: "row end" }, h("button", { class: "btn main", onclick: this.run(async () => {
          await this.api("host/ssh_keys", { keys: keys.value.split("\n").map((key) => key.trim()).filter(Boolean) });
          this.toast(this.t("Saved"));
          await this._load();
        }) }, this.t("Save")))),
      h("div", { class: "card" }, h("div", { class: "row", style: "flex-wrap:nowrap" }, unit,
        h("button", { class: "btn", onclick: showLog }, this.t("Refresh"))), log),
    ];
  }

  _vmCard(status, power, offline) {
    const vm = this._vm;
    const memory = h("input", { type: "number", min: "1024", max: String(vm.memory_max), step: "256", value: String(vm.memory), id: "memory" });
    const cpus = h("input", { type: "number", min: "1", max: String(this._state.host.cpu_count), value: String(vm.cpus), id: "cpus" });
    const auto = h("input", { type: "checkbox", checked: vm.usb_auto });
    const devices = vm.devices.map((device) => [device, h("input", { type: "checkbox", checked: vm.usb.includes(device.id) })]);
    return h("div", { class: "card" }, h("h2", {}, this.t("Home Assistant OS")), h("p", { class: "muted" }, this.t(status.text)),
      h("div", { class: "field" }, h("label", { for: "memory" }, this.t("Memory in MiB")), memory),
      h("div", { class: "field" }, h("label", { for: "cpus" }, this.t("CPU cores")), cpus),
      h("h3", {}, this.t("USB devices")),
      h("label", { class: "toggle" }, h("span", {}, this.t("Pass on radio sticks and Bluetooth automatically")), auto),
      devices.map(([device, box]) => h("label", { class: "toggle" },
        h("div", {}, h("span", {}, device.name), h("small", {}, device.id + (device.attached ? `, ${this.t("Automatic")}` : ""))), box)),
      h("div", { class: "row end" },
        h("button", { class: "btn", onclick: power("vm/restart", offline) }, this.t("Restart virtual machine")),
        h("button", { class: "btn main", onclick: this.run(async () => {
          const plugged = vm.devices.map((device) => device.id);
          const usb = [...vm.usb.filter((id) => !plugged.includes(id)), ...devices.filter(([, box]) => box.checked).map(([device]) => device.id)];
          const result = await this.api("vm/settings", { memory: Number(memory.value), cpus: Number(cpus.value), usb_auto: auto.checked, usb });
          this.toast(this.t(result.restart_required ? "The changes apply after a restart of the virtual machine." : "Saved"));
          this._vm = await this.api("vm");
        }) }, this.t("Save"))));
  }

  // One app
  _pageApp() {
    const app = this._details;
    if (!app) return h("p", {}, this.t("Loading"));
    const tabs = { info: "Info", ...(app.installed ? { config: "Configuration", log: "Log" } : {}), ...(app.documentation ? { docs: "Documentation" } : {}) };
    if (!tabs[this._tab]) this._tab = "info";
    return [
      h("div", { class: "tabs" }, Object.entries(tabs).map(([id, label]) => h("button", {
        "aria-current": this._tab === id ? "true" : null, onclick: () => { this._tab = id; this._render(); } }, this.t(label)))),
      ...[this[`_tab_${this._tab}`](app)].flat(),
    ];
  }

  _act(app, action, label, kind = "", data = {}) {
    return h("button", { class: `btn ${kind}`, disabled: !!app.job, onclick: this.run(async () => {
      await this.api(`apps/${app.slug}/${action}`, data);
      this._details = await this.api(`apps/${app.slug}`);
      this._render();
    }) }, label);
  }

  _tab_info(app) {
    const running = app.state === "started";
    const webui = app.webui && this._webui(app);
    const setting = (key, label) => h("label", { class: "toggle" }, h("span", {}, this.t(label)),
      h("input", { type: "checkbox", checked: !!app[key], onchange: this.run(async () => {
        this._details = await this.api(`apps/${app.slug}/settings`, { [key]: !app[key] });
        this._render();
      }) }));
    const gpus = this._state.gpus.filter((gpu) => gpu.usable);
    return [
      app.error && h("div", { class: "note error" }, app.error),
      !app.installed || app.issues.some((issue) => issue.level === "limited") ? app.issues.map((issue) =>
        h("div", { class: `note ${issue.level === "blocked" ? "error" : ""}` }, issue.message)) : null,
      h("div", { class: "card" }, h("div", { class: "row", style: "flex-wrap:nowrap;align-items:flex-start" }, this._icon(app),
        h("div", {}, h("h2", { style: "margin:0" }, app.name), h("div", { class: "muted" }, app.version || app.version_latest),
          h("p", {}, app.description), this._stateChip(app), safeUrl(app.url) && h("a", { href: app.url, target: "_blank", rel: "noreferrer" }, this.t("Website")))),
      this._job(app),
      h("div", { class: "row end" }, app.installed ? [
        h("button", { class: "btn danger", disabled: !!app.job, onclick: this.run(async () => {
          if (!confirm(this.t("Remove {0} and all its data?", app.name))) return;
          await this.api(`apps/${app.slug}/uninstall`, {});
          this.go("apps");
        }) }, this.t("Uninstall")),
        this._act(app, "backup", this.t("Back up")),
        app.needs_build && this._act(app, "rebuild", this.t("Rebuild")),
        running ? [this._act(app, "stop", this.t("Stop")), this._act(app, "restart", this.t("Restart"))] : this._act(app, "start", this.t("Start"), "main"),
        app.update_available && this._act(app, "update", this.t("Update to {0}", app.version_latest), "main"),
        running && app.ingress && h("button", { class: "btn main", onclick: () => this._showIngress(app.slug, true) }, this.t("Open")),
        running && webui && h("a", { class: "btn main", style: "line-height:34px;text-decoration:none", href: webui, target: "_blank", rel: "noreferrer" }, this.t("Open")),
      ] : h("button", { class: "btn main", disabled: app.blocked || !!app.job, onclick: this.run(async () => {
        await this.api(`apps/${app.slug}/install`, {});
        await this._load();
      }) }, this.t("Install")))),
      app.installed && h("div", { class: "card" },
        setting("boot", "Start on boot"), setting("watchdog", "Restart after a crash"), setting("auto_update", "Update automatically"),
        app.ingress && setting("ingress_panel", "Show in sidebar"),
        h("div", { class: "field" }, h("label", { for: "gpu" }, "GPU"), h("select", { id: "gpu", onchange: this.run(async () => {
          this._details = await this.api(`apps/${app.slug}/settings`, { gpu: this.shadowRoot.getElementById("gpu").value });
          this.toast(this.t("Restart the app to apply the changes."));
        }) }, [["none", this.t("No GPU")], ["auto", this.t("Automatic")], ...gpus.map((gpu) => [gpu.id, gpu.name])].map(([id, name]) =>
          h("option", { value: id, selected: app.gpu === id }, name))))),
    ].flat(Infinity).filter(Boolean);
  }

  _webui(app) {
    // [PROTO:ssl]://[HOST]:[PORT:80]/path, as in Home Assistant
    const url = app.webui
      .replace(/\[PROTO:(\w+)\]/, (_, option) => (app.options?.[option] ? "https" : "http"))
      .replace("[HOST]", this._state.host.ip || "")
      .replace(/\[PORT:(\d+)\]/, (_, port) => (app.host_network ? port : app.ports?.[`${port}/tcp`] ?? ""));
    return /:(\/|$)/.test(url.replace("://", "")) ? null : safeUrl(url);
  }

  _tab_docs(app) {
    const show = (text) => {
      if (!customElements.get("ha-markdown")) return h("pre", { style: "max-height:none" }, text);
      const element = document.createElement("ha-markdown");
      element.breaks = true;
      element.content = text;
      return element;
    };
    return [h("div", { class: "card" }, show(app.documentation)),
      app.changelog && h("div", { class: "card" }, h("h2", {}, this.t("Version history")), show(app.changelog.slice(0, 20000)))].filter(Boolean);
  }

  _tab_log(app) {
    const text = h("pre", {}, this.t("Loading"));
    const load = this.run(async () => {
      // Colors are terminal codes, remove them.
      text.textContent = (await this.api(`apps/${app.slug}/logs`)).replace(/\x1b\[[0-9;]*m/g, "") || this.t("No entries.");
      text.scrollTop = text.scrollHeight;
    });
    load();
    return h("div", { class: "card" }, h("div", { class: "row end", style: "margin:0 0 8px" }, h("button", { class: "btn", onclick: load }, this.t("Refresh"))), text);
  }

  _tab_config(app) {
    const names = app.translations?.[(this._hass.language || "en").split("-")[0]]?.configuration || {};
    const english = app.translations?.en?.configuration || {};
    const save = async (changes) => {
      this._details = await this.api(`apps/${app.slug}/settings`, changes);
      this._render();
      this.toast(this.t(this._details.state === "started" ? "Restart the app to apply the changes." : "Saved"));
    };
    const buttons = (key, read) => h("div", { class: "row end" },
      h("button", { class: "btn", onclick: this.run(() => save({ [key]: null })) }, this.t("Reset")),
      h("button", { class: "btn main", onclick: this.run(() => save({ [key]: read() })) }, this.t("Save")));
    let options;
    if (app.schema?.length) {
      const form = this._form(app.schema, app.options, (name) => names[name] || english[name] || {});
      // Keep options that the form does not know.
      const known = app.schema.map((field) => field.name);
      const other = Object.fromEntries(Object.entries(app.options).filter(([key]) => !known.includes(key)));
      options = [form.element, buttons("options", () => ({ ...other, ...form.read() }))];
    } else if (app.schema) {
      options = [h("p", { class: "muted" }, this.t("This app has no options."))];
    } else {
      const text = h("textarea", { style: "min-height:240px", "aria-label": this.t("Options") }, JSON.stringify(app.options, null, 2));
      options = [text, buttons("options", () => JSON.parse(text.value))];
    }
    const ports = Object.entries(app.ports || {}).map(([port, host]) => [port, h("input", { type: "number", min: "1", max: "65535",
      value: host == null ? "" : String(host), placeholder: this.t("disabled"), "aria-label": port })]);
    return [
      h("div", { class: "card" }, h("h2", {}, this.t("Options")), ...options),
      ports.length && h("div", { class: "card" }, h("h2", {}, this.t("Ports")), ports.map(([port, input]) => h("div", { class: "field" },
        h("label", {}, port), h("small", {}, app.ports_description?.[port] || ""), input)),
      buttons("ports", () => Object.fromEntries(ports.map(([port, input]) => [port, input.value ? Number(input.value) : null])))),
    ].filter(Boolean);
  }

  /** Build a form from a schema. read() returns the entered values and leaves out empty optional fields. */
  _form(schema, values, info) {
    const fields = schema.map((field) => {
      const { name = field.name, description = "", fields: nested } = info(field.name) || {};
      const value = values?.[field.name];
      const sub = (key) => nested?.[key] || {};
      if (field.multiple) return this._listField(field, Array.isArray(value) ? value : [], name, description, sub);
      if (field.type === "schema") {
        const form = this._form(field.schema, value || {}, sub);
        return { field, element: h("fieldset", {}, h("legend", {}, name), description && h("small", { class: "muted" }, description), form.element), read: form.read };
      }
      const input = this._input(field, value);
      if (field.type === "bool") {
        return { field, element: h("label", { class: "toggle" }, h("div", {}, h("span", {}, name), h("small", {}, description)), input.element), read: input.read };
      }
      return { field, element: h("div", { class: "field" }, h("label", {}, name + (field.optional ? "" : " *")), h("small", {}, description), input.element), read: input.read };
    });
    return {
      element: h("div", {}, fields.map((field) => field.element)),
      read: () => Object.fromEntries(fields.map((field) => [field.field.name, field.read()]).filter(([, value]) => value !== undefined)),
    };
  }

  _listField(field, values, name, description, sub) {
    const single = { ...field, multiple: false, optional: true };
    const list = h("div");
    const items = new Map();
    const add = (value) => {
      const item = field.type === "schema" ? this._form(field.schema, value || {}, sub) : this._input(single, value);
      const row = h("div", { class: "row", style: "flex-wrap:nowrap;align-items:flex-start;margin:4px 0" }, h("div", { style: "flex:1" }, item.element),
        h("button", { class: "btn danger", onclick: () => { items.delete(row); row.remove(); } }, this.t("Remove")));
      items.set(row, item);
      list.append(row);
    };
    values.forEach(add);
    return {
      field,
      element: h("fieldset", {}, h("legend", {}, name), description && h("small", { class: "muted" }, description), list,
        h("div", { class: "row end" }, h("button", { class: "btn", onclick: () => add(undefined) }, this.t("Add")))),
      read: () => {
        const result = [...items.values()].map((item) => item.read()).filter((value) => value !== undefined);
        return result.length || !field.optional ? result : undefined;
      },
    };
  }

  _input(field, value) {
    if (field.type === "bool") {
      const box = h("input", { type: "checkbox", checked: value === true });
      let touched = value !== undefined;
      box.addEventListener("change", () => { touched = true; });
      return { element: box, read: () => (touched || !field.optional ? box.checked : undefined) };
    }
    if (field.choices) {
      const select = h("select", {}, (field.optional || value === undefined) && h("option", { value: "" }, "–"),
        field.choices.map((option) => h("option", { value: option, selected: String(value) === option }, option)));
      return { element: select, read: () => select.value || undefined };
    }
    const numeric = ["int", "float", "port"].includes(field.type);
    const input = h("input", {
      type: numeric ? "number" : field.type === "password" ? "password" : "text", autocomplete: field.type === "password" ? "new-password" : "off",
      step: field.type === "float" ? "any" : null, min: numeric && field.min != null ? String(field.min) : null,
      max: numeric && field.max != null ? String(field.max) : null, value: value == null ? "" : String(value),
    });
    return { element: input, read: () => (input.value === "" ? (field.optional || numeric || value === undefined ? undefined : "") : numeric ? Number(input.value) : input.value) };
  }

  // Web interface of an app
  async _showIngress(slug, back) {
    this._ingress = true;
    const session = () => this._fetch(`/api/basement/ingress/${slug}`, { method: "POST" }).then((response) => response.json());
    const root = this.shadowRoot;
    const title = (this._state?.apps.find((app) => app.slug === slug) || {}).name || this._hass.panels?.[this._hass.panelUrl]?.title || "";
    const close = () => { clearInterval(this._ingressTimer); this._render(); };
    const header = back || this._narrow ? this._header(title, back ? close : null, false) : null;
    const show = (element) => root.replaceChildren(...[h("style", {}, STYLE), header, element].filter(Boolean));
    try {
      const { url, state } = await session();
      if (state !== "started") throw new Error(this.t("The app is not running."));
      show(h("iframe", { src: url, title, allow: "fullscreen; clipboard-write; microphone" }));
      clearInterval(this._ingressTimer);
      this._ingressTimer = setInterval(() => this.isConnected ? session().catch(() => {}) : clearInterval(this._ingressTimer), 60000);
    } catch (error) {
      show(h("main", {}, h("div", { class: "note error" }, error.message)));
    }
  }
}

if (!customElements.get("basement-panel")) customElements.define("basement-panel", BasementPanel);
