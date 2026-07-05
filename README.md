# ZIPFORCE BLE for Home Assistant

Home Assistant custom integration for ZIPFORCE bicycle motors/controllers over BLE.

The integration uses Home Assistant's Bluetooth stack, so it can connect through
local Bluetooth adapters and compatible ESPHome Bluetooth proxies.

## Features

- Battery percentage
- Total odometer
- Last/current trip distance
- Speed
- Cadence
- Support level
- "Read now" button for immediate polling, useful for automations

## Installation with HACS

1. Open HACS.
2. Add this repository as a custom repository.
3. Category: `Integration`.
4. Install `ZIPFORCE BLE`.
5. Restart Home Assistant.
6. Add the integration from Settings -> Devices & services.

## Manual installation

Copy `custom_components/zipforce_ble` to your Home Assistant `custom_components`
directory and restart Home Assistant.

## Setup

You need:

- Bluetooth address of your ZIPFORCE device.
- Device PIN.
- A Home Assistant Bluetooth adapter or an ESPHome Bluetooth proxy with active
  connections enabled.

The integration writes these ASCII commands to the vendor BLE characteristic:

```text
X<PIN>0
X<PIN>:
S
T
t
M
```

Notifications are parsed from frames in this format:

```text
#<key><value>*
```

Known values:

- `m`: battery percent
- `x`: total odometer in meters, exposed as km
- `z`: trip/current distance in meters, exposed as km
- `S`: speed
- `n`: cadence
- `R`: support level

## Automation Example

Use the "Read now" button when a door opens or when a bike-presence sensor turns on:

```yaml
action: button.press
target:
  entity_id: button.zipforce_read_now
```

Adjust the entity id to the actual button entity created in your Home Assistant.

## Notes

This project was reverse engineered from BLE captures and the public Android app
bundle. No private device address, PIN, or personal credentials are included in
this repository.
