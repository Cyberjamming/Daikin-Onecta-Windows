# Daikin Onecta for Windows

[Nederlands](README.nl.md)

A small Windows desktop app to control your Daikin air conditioners through the official
**Daikin Onecta cloud API**, with an optional link to **Domoticz**. English and Dutch built in.

![Screenshot](docs/screenshot.png)

Based on the MIT-licensed
[daikin-onecta-domoticz-bridge](https://github.com/VarletNL/daikin-onecta-domoticz-bridge) by VarletNL.
Companion Domoticz plugin: [Domoticz-DaikinOnecta](https://github.com/Cyberjamming/Domoticz-DaikinOnecta).

## Features
- Room and outdoor temperature, on/off, target temperature, mode and fan speed per unit
- Power use as reported by Daikin
- Optional: mirrors every unit into Domoticz (Temperature, Setpoint, On/Off, Mode, Fan, Electricity)
  and passes changes made in Domoticz back to Daikin within ~10 seconds. No dzVents script needed.
- Or use Domoticz as the source: the app then acts as a remote for the Domoticz plugin
- Pure Python standard library (tkinter), no extra packages

## Install
- **Ready-made exe:** download `DaikinOnecta.exe` from [Releases](../../releases) and run it.
  The exe is not code-signed, so Windows SmartScreen may warn you the first time
  (*More info* → *Run anyway*).
- **With Python 3.9+:** download the source, double-click `Start-Daikin.bat`
  (or `daikin_onecta_app.pyw`).
- **Build the exe yourself:** double-click `Build-exe.bat`. The result is `dist\DaikinOnecta.exe`.

## First-time setup
1. Create an app at [developer.cloud.daikineurope.com](https://developer.cloud.daikineurope.com) (*My Apps*).
   Use the **same Daikin account** (same e-mail and sign-in method) as in the Onecta mobile app.
   As Redirect URI use an https address you own or e.g. `https://example.com/`
   (the portal rejects `localhost`).
2. In the app: **Settings** → tab *Daikin account*: fill in **Client ID**, **Client secret**
   and exactly the same **Redirect URI**.
3. Click **Open Daikin sign-in page**, sign in, tick the consent box and click *I agree*.
4. Your browser goes to your redirect address with `?code=...` at the end. What the page shows
   does not matter. Copy the **whole address** from the address bar, paste it in the app and click
   **Link** (within a few minutes).

The language follows Windows by default; change it under Settings → *Language* (restart the app).

## Domoticz (optional)
1. In Domoticz: Setup → Hardware → type *Dummy (Does nothing, use scripts only)*. Note its idx.
2. In the app: Settings → tab *Domoticz*: tick the box, enter the address
   (e.g. `http://192.168.1.10:8080`), user/password and the hardware idx.
   Click *Test connection* and *Save*.
3. The app must stay open (minimised is fine) to pass Domoticz changes on to Daikin.

Already running the [Domoticz plugin](https://github.com/Cyberjamming/Domoticz-DaikinOnecta)?
Choose *Via Domoticz* and enter the plugin's hardware idx; you then don't need Daikin credentials in the app.

## Good to know
- Daikin allows **200 commands per day** (20 per minute). The app refreshes every 10 minutes by default
  (144 per day); every action costs 1 command (fan at a fixed speed: 2).
- Don't use the same Client ID in another integration at the same time (plugin, Home Assistant, ...):
  Daikin rotates the token on every use, which logs the other one out. Create a separate app in the portal per integration.
- Your settings and token are stored in `%APPDATA%\DaikinOnecta\config.json`. Never share that file.
- Empty list? You are probably using a different account in the developer portal than in the Onecta app.

## Privacy
The app only talks to Daikin's cloud (`*.onecta.daikineurope.com`) and, if enabled, to your own Domoticz.
Nothing is sent anywhere else.

## Disclaimer
Not affiliated with or endorsed by Daikin. Use at your own risk.

## License
[MIT](LICENSE). Includes work by VarletNL (daikin-onecta-domoticz-bridge), also MIT.
