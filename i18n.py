"""Tiny translation layer: English is the source language, Dutch is built in.

Use tr("English text") everywhere. The language comes from the config
("language": "en", "nl" or "" for automatic, based on the Windows language).
"""
import locale

LANGUAGES = {"": "Automatic / Automatisch", "en": "English", "nl": "Nederlands"}

NL = {
    # Settings dialog
    "Settings": "Instellingen",
    "Daikin account": "Daikin-account",
    "Step 1: details from developer.cloud.daikineurope.com (My Apps)":
        "Stap 1: gegevens uit developer.cloud.daikineurope.com (My Apps)",
    "Step 2: sign in to Daikin and give permission": "Stap 2: log in bij Daikin en geef toestemming",
    "Open Daikin sign-in page": "Open Daikin-inlogpagina",
    "Step 3: after 'I agree' you land on your redirect address (the page may show an error).\n"
    "Copy the FULL address from the address bar and paste it below.":
        "Stap 3: na 'I agree' kom je op je redirect-adres (de pagina mag een fout tonen).\n"
        "Kopieer het VOLLEDIGE adres uit de adresbalk en plak het hieronder.",
    "Link": "Koppelen",
    "Status: linked": "Status: gekoppeld",
    "Status: not linked yet": "Status: nog niet gekoppeld",
    "Refresh every (seconds, min. 300)": "Ververs elke (seconden, min. 300)",
    "Language": "Taal",
    "Where does the app get its data from?": "Waar haalt de app zijn gegevens vandaan?",
    "Directly from Daikin (this app is the link)": "Rechtstreeks van Daikin (deze app is de koppeling)",
    "Via Domoticz (the Daikin Onecta plugin in Domoticz is the link)":
        "Via Domoticz (de Daikin Onecta-plugin in Domoticz is de koppeling)",
    "With 'directly': also send data to Domoticz (without plugin)":
        "Bij 'rechtstreeks': gegevens ook naar Domoticz sturen (zonder plugin)",
    "Domoticz address": "Domoticz-adres",
    "User": "Gebruiker",
    "Password": "Wachtwoord",
    "Hardware idx": "Hardware idx",
    "Hardware idx: see Setup → Hardware in Domoticz.\n"
    "• Via Domoticz: the idx of the 'Daikin Onecta (cloud)' hardware (the plugin).\n"
    "  You then don't need to fill in anything on the Daikin account tab.\n"
    "• Directly + to Domoticz: the idx of a 'Dummy' hardware.\n\n"
    "Note: the app directly and the plugin at the same time with the same Client ID does not work.":
        "Hardware idx: zie Setup → Hardware in Domoticz.\n"
        "• Via Domoticz: het idx van de hardware 'Daikin Onecta (cloud)' (de plugin).\n"
        "  Je hoeft dan op het tabblad Daikin-account niets in te vullen.\n"
        "• Rechtstreeks + naar Domoticz: het idx van een 'Dummy'-hardware.\n\n"
        "Let op: de app rechtstreeks én de plugin tegelijk met dezelfde Client ID werkt niet.",
    "Test connection": "Test verbinding",
    "Save": "Opslaan",
    "Cancel": "Annuleren",
    "Fill in Client ID and Redirect URI first.": "Vul eerst Client ID en Redirect URI in.",
    "Paste the address from the address bar first.": "Plak eerst het adres uit de adresbalk.",
    "Linking failed:\n%s\n\nThe code is only valid for a few minutes. "
    "Open the sign-in page again and try once more.":
        "Koppelen mislukt:\n%s\n\nDe code is maar een paar minuten geldig. "
        "Open de inlogpagina opnieuw en probeer het nog eens.",
    "Linked to your Daikin account.": "Gekoppeld met je Daikin-account.",
    "Connected to Domoticz (version %s).": "Verbonden met Domoticz (versie %s).",
    "No connection to Domoticz:\n%s": "Geen verbinding met Domoticz:\n%s",
    "Restart the app to switch the language.": "Start de app opnieuw om de taal te wisselen.",
    # Unit card
    "Target:": "Doel:",
    "Apply": "Instellen",
    "Mode:": "Stand:",
    "Fan:": "Ventilator:",
    "Outdoor: %.1f °C": "Buiten: %.1f °C",
    "ON ⏻": "AAN ⏻",
    "OFF ⏻": "UIT ⏻",
    "Power use (recent, according to Daikin): %.1f kWh": "Stroomverbruik (recent, volgens Daikin): %.1f kWh",
    "Power use today: %s": "Stroomverbruik vandaag: %s",
    "%s on": "%s aan",
    "%s off": "%s uit",
    "%s target %.1f °C": "%s doel %.1f °C",
    "%s mode %s": "%s stand %s",
    "%s fan %s": "%s ventilator %s",
    # Main window
    "Refresh": "Vernieuwen",
    "Not linked yet. Click 'Settings' to link your Daikin account.":
        "Nog niet gekoppeld. Klik op 'Instellingen' om je Daikin-account te koppelen.",
    "   |   Daikin commands left today: %s": "   |   Daikin-opdrachten over vandaag: %s",
    "Error: %s": "Fout: %s",
    "Fetching…": "Bezig met ophalen…",
    "Updated at %s": "Bijgewerkt om %s",
    " · Domoticz updated": " · Domoticz bijgewerkt",
    " · Domoticz error: %s": " · Domoticz-fout: %s",
    "Sending: %s…": "Versturen: %s…",
    "done": "gelukt",
    "response %s": "antwoord %s",
    "From Domoticz: %s %s": "Vanuit Domoticz: %s %s",
    "No units found. Are you using the same account in the developer portal\n"
    "(same e-mail and sign-in method) as in the Onecta app?":
        "Geen units gevonden. Gebruik je in het developer portal hetzelfde\n"
        "account (zelfde e-mail en inlogmethode) als in de Onecta-app?",
    # Modes / fan
    "Auto": "Auto",
    "Heating": "Verwarmen",
    "Cooling": "Koelen",
    "Dry": "Drogen",
    "Fan only": "Ventilator",
    "Quiet": "Stil",
    # Core errors
    "Token request failed (HTTP %s): %s": "Token-aanvraag mislukt (HTTP %s): %s",
    "No refresh token received: %s": "Geen refresh token ontvangen: %s",
    "Token refresh failed: %s": "Token vernieuwen mislukt: %s",
    "Daikin limit reached (too many commands). Try again after %s s.":
        "Daikin-limiet bereikt (te veel opdrachten). Opnieuw proberen na %s s.",
    "Onecta %s %s failed (HTTP %s): %s": "Onecta %s %s mislukt (HTTP %s): %s",
    "Unknown fan level %s": "Onbekende ventilatorstand %s",
    "Domoticz refused the command: %s": "Domoticz weigerde de opdracht: %s",
}

_lang = "en"


def detect():
    """Dutch when Windows (or the OS) is set to Dutch, otherwise English."""
    try:
        import ctypes
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "nl" if (lcid & 0x3FF) == 0x13 else "en"
    except Exception:
        pass
    try:
        loc = locale.getlocale()[0] or ""
    except Exception:
        loc = ""
    return "nl" if loc.lower().startswith(("nl", "dutch")) else "en"


def set_language(code):
    global _lang
    _lang = code if code in ("en", "nl") else detect()


def language():
    return _lang


def tr(text):
    if _lang == "nl":
        return NL.get(text, text)
    return text
