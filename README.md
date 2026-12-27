<img src="https://raw.githubusercontent.com/BirknerAlex/ha-1komma5grad/main/images/icon.png" alt="1KOMMA5GRAD Logo" title="1KOMMA5GRAD Home Assistant Integration" align="right" height="60" />

# 1KOMMA5GRAD Home Assistant Integration

This is a HACS integration for [Home Assistant](https://www.home-assistant.io/) to integrate 1KOMMA5GRAD
into your Home Assistant instance.

This integration is not related to 1KOMMA5GRAD and not officially supported by them.

## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BirknerAlex&repository=ha-1komma5grad&category=integration)

Requires Home Assistant 2024.11 or newer.

## Limited availability

This integration is for the latest 1KOMMA5GRAD Heartbeat API.

> Warning: The new API is not available for all regions yet. The new API is required to use this integration with Home Assistant.

To check if you are using the latest generation of the Heartbeat API, check if you can log in to the
**1KOMMA5° Heartbeat** app ([iOS](https://apps.apple.com/app/1komma5-heartbeat/id6455889609),
[Android](https://play.google.com/store/apps/details?id=io.onecommafive.my.production.app)).

Currently supported regions for the new API are (as of December 2025):

- Austria
- Germany
- Netherlands
- Sweden
- Switzerland

You can check this also by going to https://gaia-charge.github.io/app-not-available/ and enter `6455889609` as App ID.
This checks if the latest iOS App is available in your region, which also uses the new API.

If you are still using https://my.1komma5.io/ for login (or the old app), you are still using the old API and please use this
https://github.com/derlangemarkus/1komma5grad_ha to integrate 1KOMMA5GRAD into Home Assistant instead.

## Configuration

Since December 2026 the 1KOMMA5° login page shows a captcha, so the integration can no longer sign in with your
password. Instead you sign in once in your own browser and paste the result into Home Assistant. After that the
integration keeps itself signed in with a refresh token; your password is never stored.

**Easiest in Chrome, Edge or Brave:** install the [1KOMMA5° login helper](https://chromewebstore.google.com/detail/bkgjchegebmlicaaneojbcbjbobalafg) from the Chrome Web Store
([details](browser-extension/README.md)). Then you do not need the developer tools: after step 4 the login tab turns
into a page that shows the address and copies it (if it does not say **Copied to the clipboard**, click
**Copy address**), so skip steps 3 and 5.

1. Add the integration. The dialog shows a link to the 1KOMMA5° login page.
2. Open the link **in a browser on your computer**, not on a phone: if the 1KOMMA5° app is installed, it takes over
   the login and the code is lost.
3. Before you sign in, open the developer tools (F12 or `Cmd+Option+I`), select the **Network** tab and enable
   **Preserve log** (Chrome, Edge) or **Persist Logs** (Firefox, in the settings of the Network tab).
4. Sign in with your 1KOMMA5° Heartbeat account. Afterwards nothing seems to happen, or the browser says it cannot
   open the address. That is expected: the login redirects to the app's address
   `io.onecommafive.my.production.app://...`, which only the app can open.
5. Copy that address:
   - **Chrome, Edge, Firefox:** in the Network tab, select the last request with status `302` (it goes to
     `/authorize/resume`) and copy the value of its `location` response header.
   - **Safari** (enable *Show features for web developers* in the settings first): the Web Inspector's Network tab
     shows the same request; the address is also often shown in the console or in the error message.
6. Paste the whole address (`io.onecommafive.my.production.app://auth.1komma5grad.com/...?code=...&state=...`) into
   the dialog within about 10 minutes. Only the `code=...` value works as well.

If the dialog says the login has expired, it shows a new link; repeat the steps with it.

Under *Settings → Devices & services → 1KOMMA5GRAD → Configure* you can change:

- **Scrape interval**: how often the live data is refreshed, 60 seconds by default (10 to 3600). Prices, savings
  and the Heartbeat AI plan are refreshed less often, see the entities below.
- **Send diagnostics**: see [Diagnostics](#diagnostics-optional).

If the sign-in expires or is revoked (for example after you changed your password or logged out everywhere), Home
Assistant asks you to re-authenticate the integration with the same steps. You have to sign in with the same
1KOMMA5° account; another account can be added as a separate entry.

**Upgrading from version 1.8 or older:** the stored password is deleted on the update and Home Assistant asks you to
re-authenticate once with the steps above.

## Entities

The integration creates the following entities per system.

### Devices

| Device | Entities |
|--------|----------|
| Heartbeat | Grid, consumption, prices, savings and the automatic mode |
| Inverter | Solar production |
| Battery | State of charge, power, energy and the battery decisions |
| EV Charger | EV chargers and the settings of the EVs |
| Heat Pump | Heat pumps and the heat pump decisions |

The Heartbeat device exists for every system, the other devices only if the API reports them. If the inverter cannot be
identified, solar production belongs to the Heartbeat device. Without a separate battery, the battery entities belong to
the inverter, or to the Heartbeat device if there is no identified inverter either. Except for the Heartbeat, the devices
are named after their model. Inverter and battery can have the same model name.

### Sensors

| Entity | Description |
|--------|-------------|
| Electricity Price | Current electricity price (incl. grid costs and VAT). Includes forecast attributes (see below). |
| Grid Feed In Power | Power currently imported from the grid (W) |
| Grid Feed Out Power | Power currently exported to the grid (W) |
| Grid Feed Power | Net grid power flow (W) |
| Consumption Power | Total household consumption (W) |
| Solar Production Power | Current solar panel output (W) |
| EV Chargers Aggregated Power | Combined power of all EV chargers (W) |
| Heat Pumps Aggregated Power | Combined power of all heat pumps (W) |
| Battery State of Charge | Battery charge level (%) |
| Battery In Power | Power flowing into the battery (W) |
| Battery Out Power | Power flowing out of the battery (W) |
| Battery Optimization Decision | Battery decision Heartbeat AI currently has planned, e.g. `BATTERY_NO_DISCHARGE`, or `NONE`. Window, price and upcoming windows as attributes. See [Battery decisions](#battery-decisions-of-heartbeat-ai) |
| Heat Pump Optimization Decision | Decision Heartbeat AI currently has planned for the heat pump, e.g. `HEATPUMP_AUTO`, or `NONE`. Only created if the system has a heat pump. See [Heat pump decisions](#heat-pump-decisions) |
| Spot Price | Current spot price (EUR/kWh, incl. VAT, without grid costs). `price_without_vat` attribute |
| Grid Costs | Current grid costs (EUR/kWh, incl. VAT). `price_without_vat` attribute |
| Grid Supply Cost Today | Cost of the energy drawn from the grid today (EUR, incl. grid costs and VAT). Other variants as attributes |
| Feed-in Earnings Today | Earnings from energy fed into the grid today (EUR) |
| Heartbeat Price | Your effective price per kWh today (EUR/kWh). `week`, `month`, `half_year` and `year` attributes |
| Comparison Price | Reference tariff your savings are compared against (EUR/kWh) |
| Heartbeat Savings 30 Days | Savings over the last 30 days (EUR) |
| Energy Trader Savings | Lifetime Energy Trader savings (EUR). `green_energy_savings` and `status` attributes |
| Energy Trader Average Monthly Savings | Average monthly Energy Trader savings (EUR) |

The last five sensors are refreshed once per hour; they stay unknown if your contract does not include the feature (e.g. Energy Trader).

Energy sensors (kWh) are also created for grid in/out, solar production, EV chargers, heat pumps, and battery in/out to enable the HA Energy Dashboard.
They integrate the power readings over time. For each of them a second `... Energy ... Today` sensor reads the daily total
measured by 1KOMMA5GRAD, which matches the dashboard of the app and resets at midnight. These daily sensors are disabled by default.

If your system has more than one EV charger or more than one heat pump, a power sensor is created for each of them
(`EV Charger <name> Power`, `Heat Pump <name> Power`) in addition to the aggregated one.

### Binary sensors

| Entity | Description |
|--------|-------------|
| Battery No Discharge Active | On while Heartbeat AI keeps the battery from discharging (`BATTERY_NO_DISCHARGE`) or charges it from the grid (`BATTERY_CHARGE_FROM_GRID`). See [Battery decisions](#battery-decisions-of-heartbeat-ai) |

### Calendar

| Entity | Description |
|--------|-------------|
| Battery Plan | The battery windows planned by Heartbeat AI as calendar events. See [Battery decisions](#battery-decisions-of-heartbeat-ai) |
| Heat Pump Plan | The heat pump windows planned by Heartbeat AI as calendar events. Only created if the system has a heat pump. See [Heat pump decisions](#heat-pump-decisions) |

### Switches

| Entity | Description |
|--------|-------------|
| Heartbeat Automatic Mode | Toggle the Energy Management System (EMS) automatic mode on/off |

### Select

| Entity | Description |
|--------|-------------|
| EV Charging Mode | Select charging mode per EV (e.g. SMART_CHARGE, SOLAR_CHARGE, QUICK_CHARGE) |

### Number

| Entity | Description |
|--------|-------------|
| EV Current State of Charge | Current EV battery charge level (0-100%). Can be set manually while the EV is in SMART_CHARGE mode. |
| EV Target State of Charge | Charge level (0-100%) the EV should reach by its departure time |

### Time

| Entity | Description |
|--------|-------------|
| EV Departure Time | Time by which the EV should have reached its target state of charge |

## Battery decisions of Heartbeat AI

Heartbeat AI plans when the home battery is held back or charged from the grid. Three entities expose this plan:

| Entity | Use it for |
|--------|------------|
| `binary_sensor.battery_no_discharge_active_YOUR_SYSTEM_ID` | **On** while the battery is held back (`BATTERY_NO_DISCHARGE`) or charged from the grid (`BATTERY_CHARGE_FROM_GRID`). The simplest trigger for automations |
| `sensor.battery_optimization_decision_YOUR_SYSTEM_ID` | The current decision as state, as sent by the API (so decisions this integration does not know yet show up as they are), `NONE` if nothing is planned for the battery |
| `calendar.battery_plan_YOUR_SYSTEM_ID` | The planned windows as events (e.g. for the calendar card or a trigger "when the next window begins"). The calendar is **on** while any battery window is active |

This is useful for loads that Heartbeat does not control, e.g. a third-party wallbox: they are covered from the home battery as regular
household load, unless you only start them while Heartbeat holds the battery anyway, so they are supplied from the grid at the cheap price.

The plan is read every 15 minutes and the states switch exactly when a 15 minute slot starts or ends. The entities are
unavailable until the plan could be fetched once.

### Available attributes

The binary sensor has all of these, the decision sensor everything except `decision` (that is its state).

| Attribute | Description |
|-----------|-------------|
| `decision` | Current battery decision of Heartbeat AI (also decisions not known to the integration), `null` if there is none |
| `window_start` / `window_end` | Start and end (ISO, UTC) of the current window. Adjacent 15 minute slots with the same decision are merged |
| `market_price` | Market price of the current 15 minute slot in EUR/kWh |
| `upcoming` | Planned battery windows as `{decision, from, to, market_price}` objects, `market_price` is the average of the window |

The plan usually only reaches a few hours ahead (the calendar also shows the last 12 hours), so `upcoming` and the calendar can be short or empty.

Calendar events are titled by decision (`Battery: no discharge`, `Battery: charge from grid`) and carry the decision and the average market price in
the description.

### Automation example

Charge a wallbox that Heartbeat cannot control only while the battery is held back:

```yaml
alias: "Charge wallbox while Heartbeat holds the battery"
triggers:
  - trigger: state
    entity_id: binary_sensor.battery_no_discharge_active_YOUR_SYSTEM_ID
    to:
      - "on"
      - "off"
actions:
  - action: "switch.turn_{{ trigger.to_state.state }}"
    target:
      entity_id: switch.my_wallbox
```

### Heat pump decisions

The same plan contains the decisions for the heat pump. If your system has a heat pump, there is a second set of entities with the same
behaviour, attributes and update times as the battery ones:

| Entity | Description |
|--------|-------------|
| `sensor.heat_pump_optimization_decision_YOUR_SYSTEM_ID` | The current heat pump decision as sent by the API (so far only `HEATPUMP_AUTO` has been seen), `NONE` if nothing is planned. Attributes: `window_start`, `window_end`, `market_price`, `upcoming` |
| `calendar.heat_pump_plan_YOUR_SYSTEM_ID` | The planned heat pump windows as events, titled `Heat pump: auto`. **On** while a window is active |

There is no binary sensor for the heat pump, as the known decision does not hold anything back.

## Electricity Price Forecast

The electricity price sensor exposes future prices (in 15 minute steps) as extra state attributes. This allows you to build automations based on upcoming prices (e.g. run appliances during the cheapest hours).

Prices for the current day are always available. Next-day prices are typically published around 14:00 CET.

### Available attributes

| Attribute | Description |
|-----------|-------------|
| `forecast` | List of future 15 minute prices as `{datetime, price}` objects (`datetime` is the start of the slot, in UTC) |
| `price_today_min` | Lowest price of the current day |
| `price_today_max` | Highest price of the current day |
| `price_today_avg` | Average price of the current day |
| `cheapest_upcoming_hour` | ISO datetime of the cheapest future full hour (average of its four 15 minute prices) |
| `cheapest_upcoming_price` | Average price of the cheapest future hour |
| `forecast_hours_available` | Number of future 15 minute prices in `forecast` (despite the name, not hours; 96 per full day, indicates if next-day prices are published) |

### Template examples

You can use these in Developer Tools > Templates or in automations:

```yaml
# Current price
{{ states('sensor.electricity_price_YOUR_SYSTEM_ID') }}

# Forecast list
{{ state_attr('sensor.electricity_price_YOUR_SYSTEM_ID', 'forecast') }}

# Cheapest upcoming hour
{{ state_attr('sensor.electricity_price_YOUR_SYSTEM_ID', 'cheapest_upcoming_hour') }}

# Average price today
{{ state_attr('sensor.electricity_price_YOUR_SYSTEM_ID', 'price_today_avg') }}
```

### Automation example

Start a device when the cheapest upcoming hour begins:

```yaml
alias: "Run dishwasher at cheapest hour"
trigger:
  - platform: template
    value_template: >
      {{ now().isoformat()[:13] ==
         state_attr('sensor.electricity_price_YOUR_SYSTEM_ID', 'cheapest_upcoming_hour')[:13] }}
action:
  - service: switch.turn_on
    target:
      entity_id: switch.dishwasher
```

### Sync EV SoC to EV Charger

If your EV integration exposes a battery level sensor (e.g. [Tesla](https://www.home-assistant.io/integrations/tesla_fleet/), [Hyundai/Kia](https://github.com/Hyundai-Homeassistant/hyundai_kia_connect), [BMW](https://www.home-assistant.io/integrations/bmw_connected_drive/), or any other), you can sync the EV's state of charge to the EV charger so it always has an accurate SoC for smart charging decisions. The example below uses Tesla, but simply replace the sensor entity with your EV's battery level sensor:

```yaml
alias: Sync EV SoC to 1KOMMA5GRAD EV Charger
description: ""
triggers:
  - entity_id: sensor.my_tesla_battery_level
    trigger: state
conditions:
  - condition: template
    value_template: |
      {{ states('sensor.my_tesla_battery_level') | int(0) > 0 and
         states('sensor.my_tesla_battery_level') | int(0) != states('number.ev_current_state_of_charge_YOUR_SYSTEM_ID') | int(0)
      }}
actions:
  - target:
      entity_id: number.ev_current_state_of_charge_YOUR_SYSTEM_ID
    data:
      value: "{{ states('sensor.my_tesla_battery_level') | int(0) }}"
    action: number.set_value
  - delay: "00:10:00"
mode: single
```

Replace `sensor.my_tesla_battery_level` with your EV's battery level sensor entity and `number.ev_current_state_of_charge_YOUR_SYSTEM_ID` with your EV charger SoC entity.

## Diagnostics (optional)

The integration can send diagnostics to the developer so that errors and changes of the 1KOMMA5GRAD API can be found and fixed quickly. This is **disabled by default**; enable it under *Settings → Devices & services → 1KOMMA5GRAD → Configure → Send diagnostics*.

When enabled, the following is sent to a [GlitchTip](https://glitchtip.com) instance (Sentry compatible) operated by the developer:

- errors and warnings of this integration, with stack traces
- log messages of this integration
- performance traces of data refreshes and API requests (URLs without query parameters, status codes, timings)
- if the API returns an error or an unexpected response: the *structure* of the response (field names and types, never your values)
- the integration version and your Heartbeat system ID

Your credentials, name, email address and host information are never sent. The integration uses its own Sentry client, separate from Home Assistant's own Sentry integration and from other integrations.

## Warning

This integration is fully community driven and not officially supported by 1KOMMA5GRAD. Use at your own risk.
We are not responsible for any damage or issues caused by using this integration.

This integration is not affiliated with or endorsed by 1KOMMA5GRAD.

This integration is regularly tested against the following Heartbeat components:

- Chint DTSU666 (Power Meter)
- Mennekes Amtron Compact 2.0S (EV Charger)

Other components like heat pumps are not tested due to lack of hardware availability.

## API documentation

The Heartbeat API calls observed in the official app are documented as an unofficial OpenAPI spec:
**[Heartbeat API on Swagger UI](https://birkneralex.github.io/ha-1komma5grad/)** ([JSON](docs/heartbeat-openapi.json)).
It is reverse-engineered, contains no personal data and may lag behind the real API.

## Contribute

If you want to contribute to this project, please have a look at the [CONTRIBUTE.md](CONTRIBUTE.md) file.
