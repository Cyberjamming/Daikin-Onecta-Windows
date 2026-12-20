"""Daikin Onecta cloud client + Domoticz sync (stdlib only).

Logic for parsing units and writing to Onecta is based on the MIT-licensed
daikin-onecta-domoticz-bridge by VarletNL
(https://github.com/VarletNL/daikin-onecta-domoticz-bridge).
"""
import base64
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

from i18n import tr

AUTH_URL = "https://idp.onecta.daikineurope.com/v1/oidc/authorize"
TOKEN_URL = "https://idp.onecta.daikineurope.com/v1/oidc/token"
API = "https://api.onecta.daikineurope.com/v1"
SCOPES = "openid onecta:basic.integration offline_access"

MODES = ["auto", "heating", "cooling", "dry", "fanOnly"]
# Display labels; translated in place by apply_language() at start-up.
MODE_LABELS = {"auto": "Auto", "heating": "Heating", "cooling": "Cooling",
               "dry": "Dry", "fanOnly": "Fan only"}
LEVEL_BY_MODE = {"auto": 10, "heating": 20, "cooling": 30, "dry": 40, "fanOnly": 50}
MODE_BY_LEVEL = {v: k for k, v in LEVEL_BY_MODE.items()}
FAN_LABELS = {10: "Auto", 20: "Quiet", 30: "1", 40: "2", 50: "3", 60: "4", 70: "5"}


def apply_language():
    """Translate the mode/fan labels after i18n.set_language() was called."""
    for k in MODE_LABELS:
        MODE_LABELS[k] = tr(_MODE_EN[k])
    for k in FAN_LABELS:
        FAN_LABELS[k] = tr(_FAN_EN[k])


_MODE_EN = dict(MODE_LABELS)
_FAN_EN = dict(FAN_LABELS)


def app_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "DaikinOnecta")
    os.makedirs(d, exist_ok=True)
    return d


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


class Config:
    DEFAULTS = {
        "client_id": "", "client_secret": "", "redirect_uri": "https://example.com/",
        "refresh_token": "", "poll_seconds": 600,
        "domoticz_enabled": False, "domoticz_url": "http://127.0.0.1:8080",
        "domoticz_user": "", "domoticz_pass": "", "domoticz_hw_idx": 0,
        "source": "daikin", "language": "",
    }

    def __init__(self, path=None):
        self.path = path or os.path.join(app_dir(), "config.json")
        self.lock = threading.Lock()
        self.data = dict(self.DEFAULTS)
        self.data.update(load_json(self.path, {}))

    def __getitem__(self, k):
        return self.data.get(k, self.DEFAULTS.get(k))

    def update(self, **kw):
        with self.lock:
            self.data.update(kw)
            save_json(self.path, self.data)

    @property
    def authorized(self):
        return bool(self["client_id"] and self["client_secret"] and self["refresh_token"])


class OnectaError(Exception):
    def __init__(self, msg, status=None, retry_after=None):
        super().__init__(msg)
        self.status = status
        self.retry_after = retry_after


# --------------------------------------------------------------------------
# OAuth helpers
# --------------------------------------------------------------------------

def authorize_url(client_id, redirect_uri):
    return AUTH_URL + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id,
        "redirect_uri": redirect_uri, "scope": SCOPES})


def code_from_pasted(text):
    """Accept either the full redirected URL or just the code."""
    text = text.strip()
    if "code=" in text:
        q = urllib.parse.urlparse(text).query or text.split("?", 1)[-1]
        vals = urllib.parse.parse_qs(q).get("code")
        if vals:
            return vals[0]
    return text


def _post_token(fields):
    body = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(TOKEN_URL, data=body, headers={
        "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise OnectaError(tr("Token request failed (HTTP %s): %s")
                          % (e.code, e.read()[:200].decode("utf-8", "replace")), e.code)


def exchange_code(client_id, client_secret, redirect_uri, code):
    d = _post_token({"grant_type": "authorization_code", "client_id": client_id,
                     "client_secret": client_secret, "code": code,
                     "redirect_uri": redirect_uri})
    if not d.get("refresh_token"):
        raise OnectaError(tr("No refresh token received: %s") % d)
    return d["refresh_token"]


# --------------------------------------------------------------------------
# Onecta client
# --------------------------------------------------------------------------

class OnectaClient:
    def __init__(self, cfg):
        self.cfg = cfg
        self.token = None
        self.lock = threading.Lock()
        self.rate_day = None
        self.rate_minute = None

    def refresh(self):
        with self.lock:
            d = _post_token({"grant_type": "refresh_token",
                             "refresh_token": self.cfg["refresh_token"],
                             "client_id": self.cfg["client_id"],
                             "client_secret": self.cfg["client_secret"]})
            if "access_token" not in d:
                raise OnectaError(tr("Token refresh failed: %s") % d)
            if d.get("refresh_token"):
                # Onecta rotates the refresh token on every refresh.
                self.cfg.update(refresh_token=d["refresh_token"])
            self.token = d["access_token"]
            return self.token

    def _request(self, method, path, body=None, retry_auth=True):
        if not self.token:
            self.refresh()
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": "Bearer " + self.token}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                self._rate(r.headers)
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            if e.headers:
                self._rate(e.headers)
            if e.code == 401 and retry_auth:
                self.token = None
                return self._request(method, path, body, retry_auth=False)
            retry = e.headers.get("Retry-After") if e.headers else None
            msg = e.read()[:200].decode("utf-8", "replace")
            if e.code == 429:
                raise OnectaError(tr("Daikin limit reached (too many commands). Try again after %s s.")
                                  % (retry or "?"), 429, retry)
            raise OnectaError(tr("Onecta %s %s failed (HTTP %s): %s")
                              % (method, path, e.code, msg), e.code, retry)

    def _rate(self, headers):
        d = headers.get("X-RateLimit-Remaining-day")
        m = headers.get("X-RateLimit-Remaining-minute")
        if d is not None:
            self.rate_day = d
        if m is not None:
            self.rate_minute = m

    def units(self):
        _, devices = self._request("GET", "/gateway-devices")
        return parse_units(devices or [])

    def patch(self, unit, characteristic, body):
        path = ("/gateway-devices/%s/management-points/%s/characteristics/%s"
                % (unit["gid"], unit["embeddedId"], characteristic))
        st, _ = self._request("PATCH", path, body)
        return st

    # High-level writes ---------------------------------------------------
    def set_power(self, unit, on):
        st = self.patch(unit, "onOffMode", {"value": "on" if on else "off"})
        unit["on"] = "on" if on else "off"
        return st

    def set_mode(self, unit, mode):
        st = self.patch(unit, "operationMode", {"value": mode})
        unit["mode"] = mode
        return st

    def set_setpoint(self, unit, value):
        value = round(float(value) * 2) / 2.0
        mode = unit.get("sp_mode") or unit.get("mode") or "auto"
        st = self.patch(unit, "temperatureControl", {
            "path": "/operationModes/%s/setpoints/roomTemperature" % mode,
            "value": value})
        unit["sp"] = value
        return st

    def set_fan(self, unit, level):
        target = fan_target_from_level(level)
        if not target:
            raise OnectaError(tr("Unknown fan level %s") % level)
        cmode, fixed = target
        fmode = unit.get("f_mode") or "heating"
        base = "/operationModes/%s/fanSpeed" % fmode
        # Order matters: currentMode=fixed first, then the value.
        st = self.patch(unit, "fanControl", {"path": base + "/currentMode", "value": cmode})
        if cmode == "fixed":
            st = self.patch(unit, "fanControl", {"path": base + "/modes/fixed", "value": fixed})
        unit["fan_level"] = level
        return st


def fan_level_from(current_mode, fixed_value):
    if current_mode == "auto":
        return 10
    if current_mode == "quiet":
        return 20
    if current_mode == "fixed":
        try:
            v = int(fixed_value)
        except (TypeError, ValueError):
            return None
        if 1 <= v <= 5:
            return 20 + v * 10
    return None


def fan_target_from_level(level):
    if level == 10:
        return "auto", None
    if level == 20:
        return "quiet", None
    if level in (30, 40, 50, 60, 70):
        return "fixed", level // 10 - 2
    return None


def effective_sp(ccv, mode):
    om = ccv.get("operationModes", {})

    def g(m):
        return om.get(m, {}).get("setpoints", {}).get("roomTemperature", {})

    for m in [mode, "heating", "cooling", "auto"] + list(om):
        sp = g(m)
        if sp.get("value") is not None:
            return sp.get("value"), m, sp.get("minValue"), sp.get("maxValue"), sp.get("stepValue")
    return None, mode, None, None, None


def energy_sum(cons):
    try:
        el = cons["value"]["electrical"]
        tot = 0.0
        for m in ("heating", "cooling"):
            for x in (el.get(m, {}) or {}).get("d", []) or []:
                if x is not None:
                    tot += float(x)
        return tot
    except Exception:
        return None


def parse_units(devices):
    units = []
    for g in devices:
        cc = next((m for m in g.get("managementPoints", [])
                   if m.get("managementPointType") == "climateControl"), None)
        if not cc:
            continue
        gid = g["id"]
        sensory = cc.get("sensoryData", {}).get("value", {})
        mode = cc.get("operationMode", {}).get("value")
        sp, sp_mode, sp_min, sp_max, sp_step = effective_sp(
            cc.get("temperatureControl", {}).get("value", {}), mode)
        fom = cc.get("fanControl", {}).get("value", {}).get("operationModes", {})
        f_mode = fcm = ffv = None
        if fom:
            f_mode = mode if mode in fom else next(
                (m for m in ("heating", "cooling", "auto") if m in fom), next(iter(fom), None))
            fs = fom.get(f_mode, {}).get("fanSpeed", {})
            fcm = fs.get("currentMode", {}).get("value")
            ffv = fs.get("modes", {}).get("fixed", {}).get("value")
        modes_allowed = cc.get("operationMode", {}).get("values") or MODES
        units.append({
            "gid": gid,
            "name": cc.get("name", {}).get("value") or gid[:8],
            "embeddedId": cc.get("embeddedId", "climateControl"),
            "room": sensory.get("roomTemperature", {}).get("value"),
            "outdoor": sensory.get("outdoorTemperature", {}).get("value"),
            "on": cc.get("onOffMode", {}).get("value"),
            "mode": mode, "modes": [m for m in modes_allowed if m in MODE_LABELS],
            "sp": sp, "sp_mode": sp_mode,
            "sp_min": sp_min if sp_min is not None else 10,
            "sp_max": sp_max if sp_max is not None else 32,
            "sp_step": sp_step or 0.5,
            "has_fan": bool(fom), "f_mode": f_mode,
            "fan_level": fan_level_from(fcm, ffv),
            "kwh": energy_sum(cc.get("consumptionData")),
        })
    return units


# --------------------------------------------------------------------------
# Domoticz sync
# --------------------------------------------------------------------------

SENSORTYPE = {"temp": 80, "setpoint": 8, "switch": 6, "selector": 1002,
              "fan": 1002, "energy": 113}
LABEL = {"temp": "Temperature", "setpoint": "Setpoint", "switch": "On/Off",
         "selector": "Mode", "fan": "Fan", "energy": "Electricity"}
MODE_NAMES = "Off|Auto|Heat|Cool|Dry|Fan"
FAN_NAMES = "Off|Auto|Quiet|1|2|3|4|5"


class DomoticzSync:
    """Mirrors units into Domoticz (same device layout as the Pi bridge) and
    picks up changes made in Domoticz by polling the device list locally.
    No dzVents script is needed."""

    def __init__(self, cfg, log):
        self.cfg = cfg
        self.log = log
        self.state_path = os.path.join(app_dir(), "domoticz_state.json")
        self.state = load_json(self.state_path, {"devices": {}, "pushed": {}})
        self.valid_idx = None

    def _call(self, params):
        url = self.cfg["domoticz_url"].rstrip("/") + "/json.htm?" + urllib.parse.urlencode(params)
        headers = {}
        if self.cfg["domoticz_user"] or self.cfg["domoticz_pass"]:
            headers["Authorization"] = "Basic " + base64.b64encode(
                ("%s:%s" % (self.cfg["domoticz_user"], self.cfg["domoticz_pass"])).encode()).decode()
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())

    def _save(self):
        save_json(self.state_path, self.state)

    def test(self):
        d = self._call({"type": "command", "param": "getversion"})
        return d.get("version", "?")

    def _devices(self):
        d = self._call({"type": "command", "param": "getdevices", "used": "true"})
        return {str(x.get("idx")): x for x in (d.get("result") or [])}

    def ensure(self, unit, kind):
        dev = self.state["devices"].setdefault(unit["gid"], {})
        if dev.get(kind):
            if self.valid_idx is None or dev[kind] in self.valid_idx:
                return dev[kind]
            dev.pop(kind)
        name = "Daikin %s %s" % (unit["name"], LABEL[kind])
        r = self._call({"type": "command", "param": "createvirtualsensor",
                        "idx": self.cfg["domoticz_hw_idx"], "sensortype": SENSORTYPE[kind],
                        "sensorname": name})
        idx = r.get("idx")
        if not idx:
            self.log("Domoticz: could not create %s: %s" % (name, r))
            return None
        idx = str(idx)
        self._call({"type": "command", "param": "renamedevice", "idx": idx, "name": name})
        if kind in ("selector", "fan"):
            names = FAN_NAMES if kind == "fan" else MODE_NAMES
            opts = "LevelNames:%s;LevelActions:%s;SelectorStyle:0;LevelOffHidden:true" % (
                names, "|" * names.count("|"))
            self._call({"type": "command", "param": "setused", "idx": idx, "name": name,
                        "used": "true",
                        "options": base64.b64encode(opts.encode()).decode()})
        dev[kind] = idx
        if self.valid_idx is not None:
            self.valid_idx.add(idx)
        self._save()
        self.log("Domoticz: device created: %s (idx %s)" % (name, idx))
        return idx

    def push(self, units):
        if self.valid_idx is None:
            try:
                self.valid_idx = set(self._devices())
            except Exception:
                self.valid_idx = None
        pushed = self.state.setdefault("pushed", {})
        for u in units:
            vals = {}
            if u["room"] is not None:
                vals["temp"] = (0, "%.1f" % float(u["room"]))
            if u["sp"] is not None:
                vals["setpoint"] = (0, "%g" % float(u["sp"]))
            if u["on"] in ("on", "off"):
                vals["switch"] = (1 if u["on"] == "on" else 0, "0")
            if u["mode"] in LEVEL_BY_MODE:
                vals["selector"] = (0, str(LEVEL_BY_MODE[u["mode"]]))
            if u.get("has_fan") and u.get("fan_level"):
                vals["fan"] = (0, str(u["fan_level"]))
            if u.get("kwh") is not None:
                vals["energy"] = (0, self._energy_counter(u))
            for kind, (nv, sv) in vals.items():
                idx = self.ensure(u, kind)
                if not idx:
                    continue
                self._call({"type": "command", "param": "udevice", "idx": idx,
                            "nvalue": nv, "svalue": sv})
                if kind == "switch":
                    pushed[idx] = "On" if nv else "Off"
                elif kind in ("setpoint", "selector", "fan"):
                    pushed[idx] = sv
        self._save()

    def _energy_counter(self, u):
        som = float(u["kwh"])
        prev = self.state.setdefault("kwh_som", {}).get(u["gid"])
        counter = float(self.state.setdefault("kwh_counter", {}).get(u["gid"], som))
        if prev is not None and som > prev + 0.0005:
            counter += som - prev
        self.state["kwh_som"][u["gid"]] = som
        self.state["kwh_counter"][u["gid"]] = counter
        return "%.0f" % (counter * 1000.0)

    def changes(self, units):
        """Return a list of (unit, kind, value) for values changed in Domoticz
        since we last pushed them."""
        try:
            devs = self._devices()
        except Exception as e:
            self.log("Domoticz not reachable: %s" % e)
            return []
        out = []
        pushed = self.state.setdefault("pushed", {})
        for u in units:
            dev = self.state["devices"].get(u["gid"], {})
            for kind in ("setpoint", "switch", "selector", "fan"):
                idx = dev.get(kind)
                d = devs.get(idx) if idx else None
                if not d:
                    continue
                if kind == "setpoint":
                    cur = d.get("SetPoint") or d.get("Data", "").split(" ")[0]
                    try:
                        cur_v = float(cur)
                        last = float(pushed.get(idx, "nan"))
                    except ValueError:
                        continue
                    if abs(cur_v - last) >= 0.25 or last != last:
                        if u["sp"] is None or abs(cur_v - float(u["sp"])) >= 0.25:
                            out.append((u, "setpoint", cur_v))
                        pushed[idx] = "%g" % cur_v
                elif kind == "switch":
                    cur = "On" if str(d.get("Status", "")).lower() == "on" else "Off"
                    if cur != pushed.get(idx):
                        if (cur == "On") != (u["on"] == "on"):
                            out.append((u, "power", cur == "On"))
                        pushed[idx] = cur
                else:
                    lvl = d.get("Level")
                    if lvl is None or str(lvl) == pushed.get(idx):
                        continue
                    lvl = int(lvl)
                    pushed[idx] = str(lvl)
                    if kind == "selector" and lvl in MODE_BY_LEVEL and MODE_BY_LEVEL[lvl] != u["mode"]:
                        out.append((u, "mode", MODE_BY_LEVEL[lvl]))
                    elif kind == "fan" and lvl in FAN_LABELS and lvl != u.get("fan_level"):
                        out.append((u, "fan", lvl))
        if out:
            self._save()
        return out


# --------------------------------------------------------------------------
# Domoticz as the data source (the Daikin Onecta Domoticz plugin is then the
# only consumer of the Daikin API; this app is a remote for Domoticz)
# --------------------------------------------------------------------------

PLUGIN_SLOTS = {1: "temp", 2: "outdoor", 3: "setpoint", 4: "switch", 5: "mode", 6: "fan", 7: "energy"}
# Device name suffixes used by the Domoticz plugin (English and Dutch versions).
PLUGIN_LABELS = ("Temperature", "Outdoor", "Setpoint", "Power", "Mode", "Fan", "Energy",
                 "Temperatuur", "Buiten", "Aan/Uit", "Stand", "Ventilator", "Stroomverbruik")


def _f(v):
    try:
        return float(str(v).split(" ")[0])
    except (TypeError, ValueError):
        return None


class DomoticzSource:
    rate_day = None

    def __init__(self, cfg):
        self.cfg = cfg
        self.dz = DomoticzSync(cfg, lambda m: None)

    @property
    def authorized(self):
        return bool(self.cfg["domoticz_url"] and self.cfg["domoticz_hw_idx"])

    def units(self):
        hw = str(self.cfg["domoticz_hw_idx"])
        d = self.dz._call({"type": "command", "param": "getdevices", "used": "true"})
        groups = {}
        for x in d.get("result") or []:
            if str(x.get("HardwareID")) != hw:
                continue
            try:
                unit_no = int(x.get("Unit"))
            except (TypeError, ValueError):
                continue
            base = (unit_no - 1) // 10 * 10
            slot = unit_no - base
            if slot in PLUGIN_SLOTS:
                groups.setdefault(base, {})[PLUGIN_SLOTS[slot]] = x
        units = []
        for base in sorted(groups):
            g = groups[base]
            any_dev = next(iter(g.values()))
            name = any_dev.get("Name", "")
            if " - " in name:
                name = name.split(" - ", 1)[1]
            for lab in PLUGIN_LABELS:
                if name.endswith(" " + lab):
                    name = name[: -len(lab) - 1]
                    break
            u = {"gid": "dz%d" % base, "name": name, "dz": {k: str(v["idx"]) for k, v in g.items()},
                 "room": None, "outdoor": None, "on": None, "mode": None, "modes": MODES,
                 "sp": None, "sp_mode": None, "sp_min": 10, "sp_max": 32, "sp_step": 0.5,
                 "has_fan": "fan" in g, "fan_level": None, "kwh": None, "energy_text": None}
            if "temp" in g:
                u["room"] = g["temp"].get("Temp", _f(g["temp"].get("Data")))
            if "outdoor" in g:
                u["outdoor"] = g["outdoor"].get("Temp", _f(g["outdoor"].get("Data")))
            if "setpoint" in g:
                u["sp"] = _f(g["setpoint"].get("SetPoint", g["setpoint"].get("Data")))
            if "switch" in g:
                u["on"] = "on" if str(g["switch"].get("Status", "")).lower() == "on" else "off"
            if "mode" in g:
                u["mode"] = MODE_BY_LEVEL.get(int(g["mode"].get("Level") or 0))
            if "fan" in g:
                lvl = int(g["fan"].get("Level") or 0)
                u["fan_level"] = lvl if lvl in FAN_LABELS else None
            if "energy" in g and g["energy"].get("CounterToday"):
                u["energy_text"] = tr("Power use today: %s") % g["energy"]["CounterToday"]
            units.append(u)
        return units

    def _cmd(self, **params):
        params["type"] = "command"
        r = self.dz._call(params)
        if r.get("status") != "OK":
            raise OnectaError(tr("Domoticz refused the command: %s") % r)
        return 200

    def set_power(self, unit, on):
        st = self._cmd(param="switchlight", idx=unit["dz"]["switch"], switchcmd="On" if on else "Off")
        unit["on"] = "on" if on else "off"
        return st

    def set_mode(self, unit, mode):
        st = self._cmd(param="switchlight", idx=unit["dz"]["mode"], switchcmd="Set Level",
                       level=LEVEL_BY_MODE[mode])
        unit["mode"] = mode
        return st

    def set_setpoint(self, unit, value):
        value = round(float(value) * 2) / 2.0
        st = self._cmd(param="setsetpoint", idx=unit["dz"]["setpoint"], setpoint="%g" % value)
        unit["sp"] = value
        return st

    def set_fan(self, unit, level):
        st = self._cmd(param="switchlight", idx=unit["dz"]["fan"], switchcmd="Set Level", level=level)
        unit["fan_level"] = level
        return st
