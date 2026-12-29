# Pyronix Cloud for Home Assistant

[![CI](https://github.com/fregster/ha-pyronix-integration/actions/workflows/ci.yml/badge.svg)](https://github.com/fregster/ha-pyronix-integration/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/fregster/ha-pyronix-integration?include_prereleases)](https://github.com/fregster/ha-pyronix-integration/releases)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%7C%20HACS-integration-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.2%2B-41BDF5.svg)](https://www.home-assistant.io)
[![PyPI](https://img.shields.io/pypi/v/pyronix-cloud.svg?label=pyronix-cloud)](https://pypi.org/project/pyronix-cloud/)

[![Open your Home Assistant instance and open this repository in the Marketplace or HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=fregster&repository=ha-pyronix-integration&category=integration)

Bring your Pyronix intruder alarm into Home Assistant. Arm, disarm and force arm from dashboards,
voice assistants and automations, see every door contact and PIR as a sensor, and get the panel's
own reason when it refuses to set.

The integration talks to the panel through the Pyronix Cloud, the same end-to-end encrypted relay
that the official **HomeControl2.0** app uses. There is no extra hardware to buy and nothing to
change on the panel: if the app works, this works. Setup takes the four details you already type
into the app.

**Verified on real panels:** Pyronix **Euro 46** (by the maintainer) and **Enforcer** (by an end
user). See [Compatibility](#compatibility).

Not affiliated with or endorsed by Pyronix or Hikvision. This is not a substitute for a monitored
alarm; see [Known limitations](#known-limitations).

## Contents

- [Why this integration](#why-this-integration)
- [What's new in 0.3.0](#whats-new-in-030)
- [Compatibility](#compatibility)
- [Features](#features)
- [How data is updated](#how-data-is-updated)
- [Installation](#installation)
- [What you need](#what-you-need)
- [Configuration options](#configuration-options)
- [Arming and force arming](#arming-and-force-arming)
- [Automation examples](#automation-examples)
- [Known limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [How it works](#how-it-works)
- [Development](#development)
- [Licence](#licence)

## Why this integration

- **Installs in minutes from the Marketplace or HACS.** One click adds the repository; the client library comes from
  PyPI. Setup is a normal Home Assistant config flow that asks for the details shown in the
  HomeControl2 app. No packet captures, emulators or extracted keys.
- **Complete alarm control.** Arm away, night and custom levels (or individual areas on area-set
  panels), disarm, and force arm with open inputs omitted, just like the app. Both level-set and
  area-set panels are supported.
- **Every input as a sensor.** Door contacts, PIRs and other inputs become binary sensors, ready
  to drive notifications, lighting and heating. Panel faults and the connection state have their
  own sensors, and the panel firmware shows on the device page.
- **Your choice of real time or app-friendly.** The panel allows only one remote session. Poll in
  short on-demand sessions that leave the app free (the default), or keep a persistent session for
  instant updates. Switch between them, or pause live updates for a set time, from a dashboard or
  an automation.
- **Secure by default.** Every arm and disarm passes an access check of your choosing: a PIN
  (stored only as a salted scrypt hash), a list of permitted Home Assistant users, or no check.
  Credentials are redacted from logs and diagnostics.
- **Clear, honest feedback.** If the panel refuses to set, the action fails with the panel's own
  reason, for example "Full Set cannot be armed: Landing DT Open". Commands are never retried
  behind your back, so an unconfirmed arm or disarm is reported, not repeated.
- **Resilient.** A single missed poll keeps the last known state instead of blanking every entity,
  live mode reconnects with back-off, and every session ends with a clean goodbye to the panel.
- **Installer-friendly.** The same device ID is sent for the same panel every time, so an alarm
  company that approves each new device only has to approve Home Assistant once.
- **Built to Home Assistant's standards.** Written to the Platinum tier of the
  [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
  (self-assessed: every rule met except the brands listing, see
  [quality_scale.yaml](custom_components/pyronix_cloud/quality_scale.yaml)), with strict typing
  and 100 % branch coverage against a simulated cloud and panel.
- **Open protocol.** The full protocol is documented in [PROTOCOL.md](PROTOCOL.md), and the
  client library [`pyronix-cloud`](https://pypi.org/project/pyronix-cloud/) works without Home
  Assistant.

See [Automation examples](#automation-examples) for ready-made YAML.

## What's new in 0.3.0

- **Live updates switch.** Turn persistent mode on or off at any time, without reloading. The
  choice survives a restart.
- **Pause live updates.** A button and the `pyronix_cloud.pause_live_updates` action (with an
  optional `duration` of up to 24 hours) free the panel for the HomeControl2 app. Home Assistant
  keeps polling at the normal interval while paused, then goes live again.
- **Live updates resume sensor.** Shows when the current pause ends.

Recent fixes (0.2.2): entities keep their last state through one missed poll, re-authentication
works on panels (such as the Enforcer) that report their ID differently, and the device ID stays
the same when you set up the same panel again. Full notes are on the
[releases page](https://github.com/fregster/ha-pyronix-integration/releases).

## Compatibility

| Item | Supported |
|---|---|
| Home Assistant | 2026.2 or later |
| Panels | Pyronix **Euro 46** (verified by the maintainer) and **Enforcer** (verified by an end user). Enforcer X, which uses a 32-character System ID, is not supported. |
| Panel connectivity | Any module that connects the panel to the Pyronix Cloud (for example DIGI-WiFi or DIGI-LAN) |
| Subscription | An active Pyronix Cloud subscription for the panel |
| Panel modes | Level-set panels (levels A to D) and area-set panels |

On the Euro 46, arming, disarming, force arming, state polling and live updates have all been
checked against the real panel.

Using another model or firmware version? Reports, good or bad, help everyone; please open an
[issue](https://github.com/fregster/ha-pyronix-integration/issues).

## Features

| HA platform | What it shows |
|---|---|
| `alarm_control_panel` | One entity per panel on level-set panels: by default level A → *away*, B → *night*, C → *custom bypass*, D → *home* (changeable in the options, and labelled with the panel's own level names). State comes from the panel's area status codes. Arming stops with the reason if an input is open; the *Force arm* action omits open inputs, as the app does (see [Arming and force arming](#arming-and-force-arming)). Area-set panels get one entity per area. |
| `binary_sensor` | One per input (zone): open/closed. |
| `button` | *Refresh now* reads the panel at once. |
| `sensor` | Diagnostic: connection state (disabled by default) and fault count, with the fault names in its `faults` attribute. *Last updated*: when the panel was last heard from. *Live updates resume*: when a pause ends. |
| `switch` | *Live updates*: on keeps the persistent session open, off polls instead. |
| `button` | *Pause live updates*: frees the panel for the app for the pause length in the options. |
| Device info | The panel firmware version, updated when the panel reports a new one. |
| Diagnostics | Download with all credentials and identifiers redacted. |

Planned: output switches, input omit, the event log and PIR-camera photos.

## How data is updated

There are two connection modes. You choose one in the options (see
[Configuration options](#configuration-options)).

- **On demand (default).** Every few minutes (default 2) and for each arm or disarm, Home
  Assistant opens a short session, reads the panel state, says goodbye and disconnects. The panel
  allows **one remote session at a time**, so the HomeControl2 app is blocked only for those few
  seconds. Changes show up at the next poll.
- **Persistent ("live updates").** Keeps one session open for instant input and area changes, and
  reconnects with back-off (5 seconds, doubling up to 5 minutes). If nothing at all arrives from
  the cloud for a little over two minutes, the session is treated as dead and reconnects.
  **While it is connected, the HomeControl2 app cannot log in.**

You can also switch modes at any time without reloading, from automations or a dashboard:

- The **Live updates** switch turns persistent mode on (on) or off (off, polling). The choice is
  saved, so it survives a restart.
- The **Pause live updates** button, or the `pyronix_cloud.pause_live_updates` action with an
  optional `duration` (up to 24 hours), says goodbye to the panel, polls instead, and goes live
  again when the time is up. Use it to free the panel for the HomeControl2 app. While paused, the
  switch shows off and the **Live updates resume** sensor shows when the pause ends. Turning the
  switch on ends a pause early; turning it off ends it for good. A pause is not kept across a
  Home Assistant restart: live updates start again.

Straight after a session ends, the Pyronix Cloud sometimes reports the panel as "not polling" for
about 35 seconds. Home Assistant then waits and opens the connection again, up to 4 more times, 10
seconds apart. Only the connection is repeated, never a command.

## Installation

You need Home Assistant 2026.2 or later.

### Marketplace or HACS (recommended)

Home Assistant 2026.11 and later include the **Marketplace** (Settings → Marketplace), which
replaces HACS. On 2026.2 to 2026.10, install [HACS](https://hacs.xyz) first. The button below
opens the right one for your version.

[![Open your Home Assistant instance and open this repository in the Marketplace or HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=fregster&repository=ha-pyronix-integration&category=integration)

1. Click the button above, or search for **Pyronix Cloud** in the Marketplace or HACS and
   install it. If it does not appear yet, add `https://github.com/fregster/ha-pyronix-integration`
   as a custom repository (category *Integration*) first. The `pyronix-cloud` library comes
   from PyPI.
2. Restart Home Assistant. HACS always needs one; the Marketplace raises a repair when it does.
3. Add the **Pyronix Cloud** integration and enter the details below.

### Manual installation

1. Download this repository (a [release](https://github.com/fregster/ha-pyronix-integration/releases)
   or a ZIP of `main`) and copy `custom_components/pyronix_cloud` into the `custom_components`
   folder of your Home Assistant configuration directory.
2. Restart Home Assistant. It installs the `pyronix-cloud` library from PyPI on first start.
3. Add the **Pyronix Cloud** integration and enter the details below.

The Marketplace and HACS tell you about new releases. With a manual install you have to check
for them yourself.

**Upgrading Home Assistant to 2026.11 or later with HACS installed:** nothing to do. Home
Assistant moves HACS downloads, custom repositories and their update entities into the
Marketplace on the first start, and your Pyronix Cloud entry and entities stay as they are.

## What you need

The same details HomeControl2 uses. Each one is listed with its label in the app:

- **Device name** (`AppUser`). This is a free-text name for the client, shown in the app under
  Settings > User Name. It defaults to the phone model and is *not* your e-mail.
- **System ID** (`PanelId`, 8 characters). You entered it when you added the panel, and the app shows it as "Panel ID:".
- **App password** (`PanelPwd`). The login screen asks for this. Your installer set it, and it is *not* your keypad code.
- **User code** (`UserCode`). The login screen asks for this too. It is your keypad code.
- An active Pyronix Cloud subscription for the panel

Setup also offers a **Live updates** tick box, which starts the entry in persistent mode, and an
**Advanced options** section with the cloud relay URL. Leave the URL alone; it is only for testing
against a fake relay. Home Assistant checks the details with one short, read-only session before
it saves them. The last setup step asks who may arm and disarm (see below).

If your alarm company has to approve each new device before it can connect, you can close the
setup form and start again once they have approved it. Home Assistant sends the same device ID
for the same panel every time, so a second approval is not needed. (The ID is derived from Home
Assistant's instance ID and the System ID; the instance ID itself is hashed and never sent.)

## Configuration options

Change these under Settings → Devices & services → Pyronix Cloud → **Configure**. Saving reloads
the integration.

| Option | What it does | Values |
|---|---|---|
| **Connection mode** | How Home Assistant talks to the panel (see [How data is updated](#how-data-is-updated)). | *On-demand* (default, recommended) or *Persistent*. Persistent locks out the HomeControl2 app. |
| **Poll interval** | Minutes between polls in on-demand mode, and while live updates are paused. Persistent mode ignores it. | 1 to 60 minutes, default 2. |
| **Pause length** | How long the **Pause live updates** button pauses live updates. | 1 to 1440 minutes, default 5. |
| **Who can arm and disarm** | Which check Home Assistant makes before it arms or disarms (see below). | *PIN* (default for new entries), *Selected users* or *Anyone*. |
| **PIN** | The PIN asked for in PIN mode. | 4 to 8 digits. Leave empty to keep the current PIN. |
| **Users** | In users mode, the Home Assistant users who may arm and disarm. | One or more active users. |
| **Allow automations and scripts** | In users mode, also allow automations and scripts, which act without a user. | Off by default. |
| **Always force arm** | Make the normal arm actions omit open inputs and arm anyway, as the app does. | Off by default. |

To change the device name, app password or user code, choose **Reconfigure** from the entry's
menu. The System ID cannot change; add a new entry for another panel.

### Who can arm and disarm

Home Assistant arms and disarms with the keypad user code you entered during setup, so the
integration adds its own check on top. An admin chooses it in the last setup step and can change
it later under Settings → Devices & services → Pyronix Cloud → Configure:

- **PIN (default).** Every arm, disarm and force arm asks for a PIN of 4 to 8 digits. You choose
  it in Home Assistant; it may be the same number as your keypad code, but it is a separate
  setting. Home Assistant stores only a salted hash of it (scrypt), never the PIN itself, and
  diagnostics redact the hash. Automations and scripts must send the PIN as `code`. To change
  the PIN, enter a new one in the options; leave the field empty to keep the current one.
- **Selected users.** Only the Home Assistant users you pick may arm and disarm; no PIN is asked
  for. Automations and scripts act without a user, so they are refused unless you also tick
  **Allow automations and scripts**.
- **Anyone.** No check: every Home Assistant user, automation and script can disarm the alarm.

A refused call fails with a message saying why (wrong PIN, user not allowed, automations not
allowed) and nothing is sent to the panel.

Entries created before this option existed keep working as **Anyone**, so an upgrade breaks no
automations. Home Assistant shows a repair issue for them until an admin saves the options with a
choice.

## Arming and force arming

The normal arm actions (*Arm away*, and on level-set panels *Arm night* and *Arm custom bypass*)
arm **without force**: if an input is open the panel will not set, and the action fails with the
panel's reason, for example "Full Set cannot be armed: Landing DT Open". Home Assistant checks the
area before sending anything, and also stops at once if the panel refuses after the command. While
the exit timer runs the entity shows *arming*.

To arm anyway, use the **Force arm** action (`pyronix_cloud.force_arm`). It omits open inputs
until the next unset, as the HomeControl2 app always does. It takes an optional `code` (the PIN)
and, on level-set panels, a `mode` (`away`, `night` or `custom_bypass`, default `away`); area
entities ignore `mode`.

```yaml
action: pyronix_cloud.force_arm
target:
  entity_id: alarm_control_panel.pyronix_alarm
data:
  mode: night
  code: "4711"
```

To make the normal arm actions behave like the app, turn on **Always force arm** in the options.

A forced set can still be refused: if the panel cancels it or reports that the area cannot be
set, the action fails at once with the panel's reason. Arming an area that is already set (or
setting, or in alarm) sends nothing to the panel.

The integration never repeats an arm or disarm on its own. If a command fails, it reports the
error and leaves the next step to you.

## Automation examples

Entity IDs follow your panel's site name and input names. The examples assume a level-set panel
named "Pyronix alarm" (the name used when the panel has no site name). Check your own IDs under
Settings → Devices & services → Pyronix Cloud. In PIN mode, automations must send the PIN as
`code`; in users mode they need **Allow automations and scripts**.

**Tell me when the alarm goes off.**

```yaml
alias: Alarm going off
triggers:
  - trigger: state
    entity_id: alarm_control_panel.pyronix_alarm
    to: triggered
actions:
  - action: notify.notify
    data:
      title: Alarm
      message: The house alarm is going off.
```

**Remind me when everyone has left and the alarm is not set.**

```yaml
alias: Alarm not set
triggers:
  - trigger: numeric_state
    entity_id: zone.home
    below: 1
    for: "00:10:00"
conditions:
  - condition: state
    entity_id: alarm_control_panel.pyronix_alarm
    state: disarmed
actions:
  - action: notify.notify
    data:
      message: Everyone has left and the alarm is not set.
```

**Set the night level at bedtime.** It fails with the reason if a door or window is open; use
`pyronix_cloud.force_arm` instead to omit open inputs. Keep the PIN in `secrets.yaml`.

```yaml
alias: Night set at bedtime
triggers:
  - trigger: time
    at: "23:30:00"
conditions:
  - condition: state
    entity_id: alarm_control_panel.pyronix_alarm
    state: disarmed
actions:
  - action: alarm_control_panel.alarm_arm_night
    target:
      entity_id: alarm_control_panel.pyronix_alarm
    data:
      code: !secret pyronix_pin
```

**Tell me about panel faults** (for example mains failure or a low battery).

```yaml
alias: Alarm panel fault
triggers:
  - trigger: numeric_state
    entity_id: sensor.pyronix_alarm_faults
    above: 0
actions:
  - action: notify.notify
    data:
      message: >
        The alarm panel reports {{ states('sensor.pyronix_alarm_faults') }} fault(s).
        Check the keypad or the HomeControl2 app.
```

**Live updates overnight, with the panel free for the app from 07:00 to 10:00.**

```yaml
alias: Pause live updates in the morning
triggers:
  - trigger: time
    at: "07:00:00"
actions:
  - action: pyronix_cloud.pause_live_updates
    target:
      entity_id: switch.pyronix_alarm_live_updates
    data:
      duration: "03:00:00"
```

To pause whenever you open the app on an iPhone, call the same action (or press
`button.pyronix_alarm_pause_live_updates`) from a Shortcuts automation for the HomeControl2 app.

**Turn on the hall light when the hall PIR sees movement** (only useful with live updates on).

```yaml
alias: Hall light on movement
triggers:
  - trigger: state
    entity_id: binary_sensor.pyronix_alarm_hall_pir
    to: "on"
actions:
  - action: light.turn_on
    target:
      entity_id: light.hall
```

## Known limitations

- **One remote session at a time.** The panel lets only one remote client in. In persistent mode
  Home Assistant holds that session, so the HomeControl2 app (yours and everyone else's) cannot
  log in. In on-demand mode the app is blocked for a few seconds at each poll. If the app is in
  use when Home Assistant polls, that poll fails with "panel busy", and the reverse.
- **Cloud only.** Everything goes through the Pyronix Cloud, as the app does. It needs internet
  access at home and at the panel, a working Pyronix Cloud and an active subscription for the
  panel. There is no local connection.
- **On-demand mode is not real time.** A change shows up at the next poll, up to the poll
  interval later. Use persistent mode if you need instant updates, and accept that it locks out
  the app.
- **Not a monitored alarm.** Do not rely on Home Assistant to tell you about a break-in. Keep
  your alarm's own signalling or monitoring.
- **Verified hardware.** Verified on a Euro 46 and an Enforcer. Other firmware versions are
  expected to work; Enforcer X is not supported.
- **One command at a time.** A second arm or disarm while the first is still running fails with
  an error saying the panel is already busy with another command.
- **No automatic retries of commands.** If the panel does not confirm a command, the integration
  does not know whether it worked, and leaves the next step to you.
- **Commands may wait.** Straight after a session, the cloud can refuse a new one for about 35
  seconds (see [How data is updated](#how-data-is-updated)), so an arm or disarm can take that
  much longer.
- **Not every feature yet.** Outputs, input omit, the event log and PIR-camera photos are not
  supported.
- **Guessed sensor types.** An input's device class (motion, door, smoke) is guessed from its type
  and name. Change it in the entity settings if it is wrong.
- **Removed inputs stay.** Inputs that the panel no longer reports are not removed
  automatically. Delete their entities yourself.
- **The cloud sees your app password.** Like the app, the integration sends the panel's app
  password to the Pyronix Cloud inside TLS (see [PROTOCOL.md](PROTOCOL.md) §12).
- **Unofficial.** The protocol was worked out from the app. A Pyronix change to the cloud or the
  app could break the integration without notice.

## Troubleshooting

Many errors appear in two places: as a message when setup or an action fails, and, for a poll,
as "Failed to read the panel state (*ErrorName*)" in the log while the entities are unavailable.
Both are listed below.

A single failed poll is usually the cloud relay having a bad moment, so in on-demand mode the
entities keep the last panel state for one missed poll; the log shows a warning and the
**Connection state** sensor shows `error`. They become unavailable only if the next poll fails
too. A failed login is never forgiven like this: it asks you to re-authenticate at once.

### The panel rejected the System ID, app password or user code

Shown during setup (`invalid_auth`), or as a request to re-authenticate the integration
(`auth_failed`, `AuthenticationError` or `AccessDeniedError`).

1. Check the details against the HomeControl2 app. The app password is set by your installer and
   is *not* your keypad code. The System ID is 8 characters.
2. For an existing entry, Home Assistant shows a re-authentication prompt under Settings →
   Devices & services. Enter the correct app password and user code there.
3. Do not try again and again. Repeated failed logins may lock the panel or raise a tamper alert.

### The panel is busy with another remote session

`panel_busy`, or `PanelBusyError` in the log. Another client holds the panel's single remote
session, usually the HomeControl2 app, or another Home Assistant using persistent mode.

1. Close the app (or log out of it) and wait a minute.
2. Try again, or wait for the next poll.
3. If this happens often, use on-demand mode everywhere, or a longer poll interval.

### The panel is not connected to the Pyronix Cloud

`panel_offline`, or `PanelOfflineError` in the log. The cloud says the panel is not polling it.

1. Straight after a session this can be the cloud's ~35-second pause. Home Assistant waits and
   tries again on its own; check whether the next poll works.
2. If it persists, check that the app can reach the panel. If it cannot, check the panel's
   internet module (for example DIGI-WiFi or DIGI-LAN): power, network cable or Wi-Fi, and the
   router.

### The panel's Pyronix Cloud subscription has expired

`subscription_expired`, or `SubscriptionExpiredError` in the log. Renew the subscription through
the app or your installer, then reload the integration.

### Failed to connect to the Pyronix Cloud

`cannot_connect`, or `CommunicationError`, `PyronixTimeoutError`, `ConnectionClosedError` or
`ProtocolError` in the log. Home Assistant could not reach the cloud, or the session broke off.
Check Home Assistant's internet access and DNS, and that outgoing HTTPS (port 443) to
`app.pyronixcloud.com` is allowed. A single failure is usually temporary; the next poll or
reconnect tries again.

### Arming fails: "*area* cannot be armed: *reason*"

`arm_refused`. The panel will not set the area: it is not ready, or it cancelled the set. The
reason is what the panel reports, for example "Landing DT Open".

1. Close the door or window, or fix the fault, and arm again.
2. Or use **Force arm** (or **Always force arm**) to omit open inputs. The panel can still cancel
   a forced set, for example because of a fault that cannot be omitted; the message then gives
   the panel's reason.

### The panel did not confirm the command

`command_not_confirmed`. Home Assistant sent the arm or disarm, but the panel did not report the
change in time, or the connection dropped after the command went out. **The command may still
have reached the panel.**

1. Check the panel's state first: wait for the next poll, or look at the keypad or the app.
2. Only then decide whether to send the command again. Never repeat it blindly, and do not build
   automations that retry it in a loop.

### The panel is already busy with another command

Another arm or disarm is still running. Wait for it to finish, then check the state before you
send another.

### The user code is not allowed to set or unset these areas

`not_permitted`. The keypad user code in the entry does not have rights to those areas. Ask your
installer or master user to give that user the areas, or reconfigure the entry with a user code
that has them. **This arm mode is not available** (`mode_not_supported`) means the level is not
in use, or the user code may not set it.

### The PIN is missing or wrong / user or automations not allowed

`invalid_code`, `user_not_allowed` or `automation_not_allowed`. Home Assistant's own check refused
the call and sent nothing to the panel. Enter the PIN, send it as `code` from automations, or
change [Who can arm and disarm](#who-can-arm-and-disarm) in the options.

### The panel session is not connected

`not_connected`. Persistent mode is reconnecting. Wait for it; the **Connection state**
diagnostic sensor (enable it first) shows when it is back.

### Repair notice "Choose who can arm and disarm"

The entry was created before the access option existed, so anyone can arm and disarm. Open the
options, choose an access rule and save.

### The HomeControl2 app cannot log in

Persistent mode holds the panel's only remote session. Press **Pause live updates** (or call
`pyronix_cloud.pause_live_updates`) to free it for a while, turn the **Live updates** switch off,
or accept that the app cannot be used while Home Assistant is connected.

### Debug logs and diagnostics

To capture a debug log, open Settings → Devices & services → Pyronix Cloud, choose **Enable debug
logging**, reproduce the problem, then choose **Disable debug logging** to download the log. Or
add this to `configuration.yaml` and restart:

```yaml
logger:
  default: warning
  logs:
    custom_components.pyronix_cloud: debug
    pyronix_cloud: debug
```

The integration never logs the app password, the user code or the PIN. Logs can still contain
area and input names, so read them before you share them.

To download diagnostics, open the panel's device page and choose **Download diagnostics**.
Credentials, the System ID, the site name, the PIN hash and the names of people in the panel
state are redacted. Attach the diagnostics and the log to an
[issue](https://github.com/fregster/ha-pyronix-integration/issues).

## Removing the integration

1. Go to Settings → Devices & services → Pyronix Cloud, open the entry's menu (⋮) and choose
   **Delete**. Home Assistant says goodbye to the panel and closes the session. The stored
   credentials, the PIN hash and the entities go with the entry.
2. If you installed from the Marketplace or HACS, open it, find **Pyronix Cloud**, choose
   **Remove** from its menu, and restart Home Assistant. For a manual install, delete
   `custom_components/pyronix_cloud` from your configuration directory and restart.
3. Edit or delete automations and scripts that use its entities or `pyronix_cloud.force_arm`.

Nothing is left on the panel: the integration changes no panel settings and installs nothing on
it, so the HomeControl2 app works as before. Past sessions stay in the panel's event log under the
device name you chose.

## How it works

The panel has no local API that the app uses. Everything goes through the Pyronix Cloud:

```
Home Assistant ──WSS──▶ wss://app.pyronixcloud.com ──(panel uplink)──▶ Panel
        └────────── end-to-end session: ECDH P-256 + AES-128-CFB ──────────┘
```

1. **Cloud relay.** An XML-like handshake identifies the panel and opens a relay.
2. **Encrypted panel session.** Binary frames are protected with keys derived from an ECDH
   exchange and the panel's app password.
3. **Application layer.** The client sends one-byte opcodes (arm, disarm, omit, outputs, log). The
   panel replies with JSON documents (panel, areas, inputs, outputs, user, faults, log).

The full specification is in [PROTOCOL.md](PROTOCOL.md).

## Development

### Repository layout

```
PROTOCOL.md                 Reverse-engineered protocol specification
probe/                      Stand-alone read-only protocol test script (step 1)
src/pyronix_cloud/          Async client library, no HA dependency (published as pyronix-cloud)
src/pyronix_cloud/testing/  Fake cloud relay + panel for offline tests and dev instances
custom_components/pyronix_cloud/   Home Assistant integration
tests/                      Library tests; tests/integration/ holds the HA tests
apk/, decompiled/, reference/  Local-only reverse-engineering inputs (gitignored, never committed)
```

### Roadmap

1. ~~Probe~~: done; read-only live sessions answered most of PROTOCOL.md §13.
2. ~~Library~~ and ~~integration~~: done; verified on a live Euro 46 and Enforcer.
3. ~~Live updates switch and timed pause~~: done in 0.3.0.
4. Outputs, input omit, the event log and PIR-camera photos.
5. ~~Publish `pyronix-cloud` to PyPI~~ and list in the HACS default repository; later, HA core.

### Developing against the fake panel

```bash
uv run python -m pyronix_cloud.testing --port 8765
```

This serves a fake cloud relay and panel on `ws://127.0.0.1:8765` and prints its test
credentials. In the config flow, open **Advanced** and set the cloud relay URL to it.

### Trying the probe

```bash
cp .env.example .env        # then fill in your panel details
# see probe/README.md for install and run instructions
```

`.env` is gitignored. Never commit credentials, captures or logs that contain them.

### Contributing

See [AGENTS.md](AGENTS.md) for conventions, safety rules and the development workflow. These apply
to human and AI contributors alike.

## Licence

- The `pyronix_cloud` library, the probe and the documentation are licensed under the
  [GNU LGPL v3.0 or later](LICENSES/LGPL-3.0-or-later.txt), which builds on the
  [GNU GPL v3.0](COPYING).
- The Home Assistant integration (`custom_components/`) is licensed under the
  [Apache License 2.0](LICENSES/Apache-2.0.txt).

Per-file licensing follows the [REUSE](https://reuse.software) specification
(see [REUSE.toml](REUSE.toml)).

## Legal

This project is for interoperability with hardware you own. The APK and decompiled sources are
used locally for analysis and are never redistributed.
