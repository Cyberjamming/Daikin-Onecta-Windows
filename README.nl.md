# Daikin Onecta voor Windows

[English](README.md)

Een kleine Windows-app om je Daikin-airco's te bedienen via de officiële
**Daikin Onecta cloud-API**, met optionele koppeling naar **Domoticz**. Nederlands en Engels ingebouwd.

![Schermafbeelding](docs/screenshot-nl.png)

Gebaseerd op de MIT-gelicenseerde
[daikin-onecta-domoticz-bridge](https://github.com/VarletNL/daikin-onecta-domoticz-bridge) van VarletNL.
Bijbehorende Domoticz-plugin: [Domoticz-DaikinOnecta](https://github.com/Cyberjamming/Domoticz-DaikinOnecta).

## Wat kan het
- Kamer- en buitentemperatuur, aan/uit, doeltemperatuur, stand en ventilator per unit
- Stroomverbruik volgens Daikin
- Optioneel: zet elke unit in Domoticz (Temperature, Setpoint, On/Off, Mode, Fan, Electricity)
  en stuurt wijzigingen uit Domoticz binnen ~10 seconden door naar Daikin. Geen dzVents-script nodig.
- Of gebruik Domoticz als bron: de app is dan een afstandsbediening voor de Domoticz-plugin
- Alleen de standaard Python-bibliotheek (tkinter), geen extra pakketten

## Installeren
- **Kant-en-klare exe:** download `DaikinOnecta.exe` bij [Releases](../../releases) en start hem.
  De exe is niet digitaal ondertekend, dus Windows SmartScreen kan de eerste keer waarschuwen
  (*Meer informatie* → *Toch uitvoeren*).
- **Met Python 3.9+:** download de broncode en dubbelklik `Start-Daikin.bat`
  (of `daikin_onecta_app.pyw`).
- **Zelf de exe bouwen:** dubbelklik `Build-exe.bat`. Het resultaat staat in `dist\DaikinOnecta.exe`.

## Eerste keer koppelen
1. Maak een app aan op [developer.cloud.daikineurope.com](https://developer.cloud.daikineurope.com) (*My Apps*).
   Gebruik **hetzelfde Daikin-account** (zelfde e-mail en inlogmethode) als in de Onecta-app.
   Als Redirect URI een https-adres van jezelf of bijvoorbeeld `https://example.com/`
   (`localhost` wordt door het portal geweigerd).
2. In de app: **Instellingen** → tab *Daikin-account*: vul **Client ID**, **Client secret**
   en exact dezelfde **Redirect URI** in.
3. Klik **Open Daikin-inlogpagina**, log in, vink de toestemming aan en klik *I agree*.
4. Je browser gaat naar je redirect-adres met `?code=...` erachter. Wat de pagina toont maakt niet uit.
   Kopieer het **hele adres** uit de adresbalk, plak het in de app en klik **Koppelen** (binnen een paar minuten).

De taal volgt standaard Windows; wijzigen kan via Instellingen → *Taal* (daarna de app opnieuw starten).

## Domoticz (optioneel)
1. In Domoticz: Setup → Hardware → type *Dummy (Does nothing, use scripts only)*. Noteer het idx.
2. In de app: Instellingen → tab *Domoticz*: vink aan, vul het adres (bv. `http://192.168.1.10:8080`),
   gebruiker/wachtwoord en het hardware-idx in. Klik *Test verbinding* en *Opslaan*.
3. De app moet open blijven (mag geminimaliseerd) om wijzigingen uit Domoticz door te geven.

Gebruik je al de [Domoticz-plugin](https://github.com/Cyberjamming/Domoticz-DaikinOnecta)?
Kies *Via Domoticz* en vul het hardware-idx van de plugin in; dan zijn er in de app geen Daikin-gegevens nodig.

## Goed om te weten
- Daikin staat **200 opdrachten per dag** toe (20 per minuut). De app ververst standaard elke 10 minuten
  (144 per dag); elke bediening kost 1 opdracht (ventilator op vaste stand: 2).
- Gebruik dezelfde Client ID niet tegelijk in een andere koppeling (plugin, Home Assistant, ...):
  Daikin vernieuwt de sleutel bij elk gebruik, waardoor de andere eruit valt. Maak per koppeling een eigen app in het portal.
- Instellingen en sleutel staan in `%APPDATA%\DaikinOnecta\config.json`. Deel dat bestand nooit.
- Lege lijst? Dan gebruik je in het developer portal waarschijnlijk een ander account dan in de Onecta-app.

## Privacy
De app praat alleen met de cloud van Daikin (`*.onecta.daikineurope.com`) en, als je dat aanzet, met je eigen Domoticz.
Er gaat niets naar andere partijen.

## Disclaimer
Niet verbonden aan of goedgekeurd door Daikin. Gebruik op eigen risico.

## Licentie
[MIT](LICENSE). Bevat werk van VarletNL (daikin-onecta-domoticz-bridge), ook MIT.
