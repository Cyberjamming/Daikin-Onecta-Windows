"""Daikin Onecta for Windows - desktop app with optional Domoticz link.

Start: double-click this file (Python 3.9+ with tkinter, standard on Windows),
or use the built DaikinOnecta.exe. English and Dutch (Settings -> Language).
"""
import queue
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from tkinter import messagebox, ttk

import onecta_core as oc
from i18n import LANGUAGES, tr
import i18n

APP_TITLE = "Daikin Onecta"
MIN_POLL = 300  # never poll faster than every 5 min (200 calls/day limit)


class SetupDialog(tk.Toplevel):
    """Settings: Daikin account link + Domoticz."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        cfg = app.cfg
        self.title(tr("Settings"))
        self.resizable(False, False)
        self.transient(app.root)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        # --- Daikin tab ---
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text=tr("Daikin account"))
        self.v = {}
        row = 0
        ttk.Label(f, text=tr("Step 1: details from developer.cloud.daikineurope.com (My Apps)"),
                  font=("Segoe UI", 9, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        for key, label, show in (("client_id", "Client ID", None),
                                 ("client_secret", "Client secret", "*"),
                                 ("redirect_uri", "Redirect URI", None)):
            ttk.Label(f, text=label).grid(row=row, column=0, sticky="w", pady=2)
            self.v[key] = tk.StringVar(value=cfg[key])
            ttk.Entry(f, textvariable=self.v[key], width=55, show=show or "").grid(
                row=row, column=1, sticky="we", pady=2)
            row += 1
        ttk.Label(f, text=tr("Step 2: sign in to Daikin and give permission"),
                  font=("Segoe UI", 9, "bold")).grid(row=row, column=0, columnspan=2, sticky="w", pady=(10, 0))
        row += 1
        ttk.Button(f, text=tr("Open Daikin sign-in page"), command=self.open_login).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=2)
        row += 1
        ttk.Label(f, text=tr("Step 3: after 'I agree' you land on your redirect address (the page may show an error).\n"
                              "Copy the FULL address from the address bar and paste it below.")).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(10, 2))
        row += 1
        self.v["pasted"] = tk.StringVar()
        ttk.Entry(f, textvariable=self.v["pasted"], width=70).grid(row=row, column=0, columnspan=2, sticky="we")
        row += 1
        ttk.Button(f, text=tr("Link"), command=self.link).grid(row=row, column=0, sticky="w", pady=6)
        self.status = ttk.Label(f, text=tr("Status: linked") if cfg.authorized else tr("Status: not linked yet"))
        self.status.grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(f, text=tr("Refresh every (seconds, min. 300)")).grid(row=row, column=0, sticky="w", pady=(10, 0))
        self.v["poll_seconds"] = tk.StringVar(value=str(cfg["poll_seconds"]))
        ttk.Entry(f, textvariable=self.v["poll_seconds"], width=8).grid(row=row, column=1, sticky="w", pady=(10, 0))
        row += 1
        ttk.Label(f, text=tr("Language")).grid(row=row, column=0, sticky="w", pady=(6, 0))
        self.v["language"] = tk.StringVar(value=LANGUAGES.get(cfg["language"], LANGUAGES[""]))
        ttk.Combobox(f, textvariable=self.v["language"], state="readonly", width=24,
                     values=list(LANGUAGES.values())).grid(row=row, column=1, sticky="w", pady=(6, 0))

        # --- Domoticz tab ---
        g = ttk.Frame(nb, padding=10)
        nb.add(g, text="Domoticz")
        self.v["source"] = tk.StringVar(value=cfg["source"])
        ttk.Label(g, text=tr("Where does the app get its data from?"), font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(g, text=tr("Directly from Daikin (this app is the link)"), value="daikin",
                        variable=self.v["source"]).grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(g, text=tr("Via Domoticz (the Daikin Onecta plugin in Domoticz is the link)"),
                        value="domoticz", variable=self.v["source"]).grid(row=2, column=0, columnspan=2, sticky="w")
        self.v["domoticz_enabled"] = tk.BooleanVar(value=cfg["domoticz_enabled"])
        ttk.Checkbutton(g, text=tr("With 'directly': also send data to Domoticz (without plugin)"),
                        variable=self.v["domoticz_enabled"]).grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        r = 4
        for key, label, show in (("domoticz_url", "Domoticz address", None),
                                 ("domoticz_user", "User", None),
                                 ("domoticz_pass", "Password", "*"),
                                 ("domoticz_hw_idx", "Hardware idx", None)):
            ttk.Label(g, text=tr(label)).grid(row=r, column=0, sticky="w", pady=2)
            self.v[key] = tk.StringVar(value=str(cfg[key]))
            ttk.Entry(g, textvariable=self.v[key], width=40, show=show or "").grid(row=r, column=1, sticky="we", pady=2)
            r += 1
        ttk.Label(g, text=tr("Hardware idx: see Setup → Hardware in Domoticz.\n"
                              "• Via Domoticz: the idx of the 'Daikin Onecta (cloud)' hardware (the plugin).\n"
                              "  You then don't need to fill in anything on the Daikin account tab.\n"
                              "• Directly + to Domoticz: the idx of a 'Dummy' hardware.\n\n"
                              "Note: the app directly and the plugin at the same time with the same Client ID does not work.")).grid(
            row=r, column=0, columnspan=2, sticky="w", pady=(8, 4))
        r += 1
        ttk.Button(g, text=tr("Test connection"), command=self.test_domoticz).grid(row=r, column=0, sticky="w")

        b = ttk.Frame(self)
        b.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(b, text=tr("Save"), command=self.save).pack(side="right")
        ttk.Button(b, text=tr("Cancel"), command=self.destroy).pack(side="right", padx=6)
        self.grab_set()

    def _store(self):
        try:
            poll = max(MIN_POLL, int(self.v["poll_seconds"].get()))
        except ValueError:
            poll = 600
        try:
            hw = int(self.v["domoticz_hw_idx"].get() or 0)
        except ValueError:
            hw = 0
        self.app.cfg.update(
            client_id=self.v["client_id"].get().strip(),
            client_secret=self.v["client_secret"].get().strip(),
            redirect_uri=self.v["redirect_uri"].get().strip(),
            poll_seconds=poll,
            domoticz_enabled=bool(self.v["domoticz_enabled"].get()),
            domoticz_url=self.v["domoticz_url"].get().strip(),
            domoticz_user=self.v["domoticz_user"].get(),
            domoticz_pass=self.v["domoticz_pass"].get(),
            domoticz_hw_idx=hw,
            source=self.v["source"].get(),
            language=next((k for k, v in LANGUAGES.items() if v == self.v["language"].get()), ""))

    def open_login(self):
        cid, uri = self.v["client_id"].get().strip(), self.v["redirect_uri"].get().strip()
        if not cid or not uri:
            messagebox.showwarning(APP_TITLE, tr("Fill in Client ID and Redirect URI first."), parent=self)
            return
        webbrowser.open(oc.authorize_url(cid, uri))

    def link(self):
        self._store()
        code = oc.code_from_pasted(self.v["pasted"].get())
        if not code:
            messagebox.showwarning(APP_TITLE, tr("Paste the address from the address bar first."), parent=self)
            return
        cfg = self.app.cfg
        try:
            rt = oc.exchange_code(cfg["client_id"], cfg["client_secret"], cfg["redirect_uri"], code)
        except Exception as e:
            messagebox.showerror(APP_TITLE, tr("Linking failed:\n%s\n\nThe code is only valid for a few minutes. "
                                    "Open the sign-in page again and try once more.") % e, parent=self)
            return
        cfg.update(refresh_token=rt)
        self.app.daikin.token = None
        self.status.config(text=tr("Status: linked"))
        messagebox.showinfo(APP_TITLE, tr("Linked to your Daikin account."), parent=self)
        self.app.request_refresh()

    def test_domoticz(self):
        self._store()
        try:
            ver = oc.DomoticzSync(self.app.cfg, print).test()
            messagebox.showinfo(APP_TITLE, tr("Connected to Domoticz (version %s).") % ver, parent=self)
        except Exception as e:
            messagebox.showerror(APP_TITLE, tr("No connection to Domoticz:\n%s") % e, parent=self)

    def save(self):
        old_lang = self.app.cfg["language"]
        self._store()
        if self.app.cfg["language"] != old_lang:
            messagebox.showinfo(APP_TITLE, tr("Restart the app to switch the language."), parent=self)
        self.app.reset_domoticz()
        self.destroy()
        self.app.request_refresh()


class UnitCard(ttk.LabelFrame):
    def __init__(self, master, app, unit):
        super().__init__(master, text=unit["name"], padding=10)
        self.app = app
        self.unit = unit
        self.room = ttk.Label(self, font=("Segoe UI", 26))
        self.room.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))
        self.outdoor = ttk.Label(self, foreground="#666")
        self.outdoor.grid(row=2, column=0, sticky="w")

        self.power_btn = ttk.Button(self, width=10, command=self.toggle_power)
        self.power_btn.grid(row=0, column=1, sticky="w")

        sp = ttk.Frame(self)
        sp.grid(row=1, column=1, sticky="w", pady=4)
        ttk.Label(sp, text=tr("Target:")).pack(side="left")
        ttk.Button(sp, text="−", width=3, command=lambda: self.bump(-1)).pack(side="left", padx=2)
        self.sp_var = tk.StringVar()
        ttk.Label(sp, textvariable=self.sp_var, width=6, anchor="center",
                  font=("Segoe UI", 12, "bold")).pack(side="left")
        ttk.Button(sp, text="+", width=3, command=lambda: self.bump(1)).pack(side="left", padx=2)
        self.apply_btn = ttk.Button(sp, text=tr("Apply"), command=self.apply_sp, state="disabled")
        self.apply_btn.pack(side="left", padx=(6, 0))

        row = ttk.Frame(self)
        row.grid(row=2, column=1, sticky="w")
        ttk.Label(row, text=tr("Mode:")).pack(side="left")
        self.mode_var = tk.StringVar()
        self.mode_cb = ttk.Combobox(row, textvariable=self.mode_var, state="readonly", width=11)
        self.mode_cb.pack(side="left", padx=(2, 10))
        self.mode_cb.bind("<<ComboboxSelected>>", self.on_mode)
        self.fan_var = tk.StringVar()
        self.fan_cb = None
        if unit.get("has_fan"):
            ttk.Label(row, text=tr("Fan:")).pack(side="left")
            self.fan_cb = ttk.Combobox(row, textvariable=self.fan_var, state="readonly", width=6,
                                       values=list(oc.FAN_LABELS.values()))
            self.fan_cb.pack(side="left", padx=2)
            self.fan_cb.bind("<<ComboboxSelected>>", self.on_fan)
        self.energy = ttk.Label(self, foreground="#666")
        self.energy.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.pending_sp = None
        self.update_unit(unit)

    def update_unit(self, u):
        self.unit = u
        self.room.config(text="%.1f °C" % u["room"] if u["room"] is not None else "– °C")
        self.outdoor.config(text=tr("Outdoor: %.1f °C") % u["outdoor"] if u["outdoor"] is not None else "")
        self.power_btn.config(text=tr("ON ⏻") if u["on"] == "on" else tr("OFF ⏻"))
        if self.pending_sp is None:
            self.sp_var.set("%.1f" % u["sp"] if u["sp"] is not None else "–")
        self.mode_cb.config(values=[oc.MODE_LABELS[m] for m in u["modes"]])
        self.mode_var.set(oc.MODE_LABELS.get(u["mode"], u["mode"] or ""))
        if self.fan_cb is not None:
            self.fan_var.set(oc.FAN_LABELS.get(u.get("fan_level"), ""))
        if u.get("energy_text"):
            self.energy.config(text=u["energy_text"])
        else:
            self.energy.config(text=tr("Power use (recent, according to Daikin): %.1f kWh") % u["kwh"]
                               if u.get("kwh") is not None else "")

    def toggle_power(self):
        on = self.unit["on"] != "on"
        self.app.write(self.unit, "power", on, (tr("%s on") if on else tr("%s off")) % self.unit["name"])

    def bump(self, direction):
        u = self.unit
        cur = self.pending_sp if self.pending_sp is not None else u["sp"]
        if cur is None:
            return
        step = float(u.get("sp_step") or 0.5)
        new = min(max(float(cur) + direction * step, float(u["sp_min"])), float(u["sp_max"]))
        self.pending_sp = new
        self.sp_var.set("%.1f" % new)
        self.apply_btn.config(state="normal")

    def apply_sp(self):
        if self.pending_sp is None:
            return
        v = self.pending_sp
        self.pending_sp = None
        self.apply_btn.config(state="disabled")
        self.app.write(self.unit, "setpoint", v, tr("%s target %.1f °C") % (self.unit["name"], v))

    def on_mode(self, _e=None):
        label = self.mode_var.get()
        mode = next((m for m, l in oc.MODE_LABELS.items() if l == label), None)
        if mode and mode != self.unit["mode"]:
            self.app.write(self.unit, "mode", mode, tr("%s mode %s") % (self.unit["name"], label))

    def on_fan(self, _e=None):
        label = self.fan_var.get()
        lvl = next((k for k, l in oc.FAN_LABELS.items() if l == label), None)
        if lvl and lvl != self.unit.get("fan_level"):
            self.app.write(self.unit, "fan", lvl, tr("%s fan %s") % (self.unit["name"], label))


class App:
    def __init__(self):
        self.cfg = oc.Config()
        i18n.set_language(self.cfg["language"])
        oc.apply_language()
        self.daikin = oc.OnectaClient(self.cfg)
        self.domsrc = oc.DomoticzSource(self.cfg)
        self.domo = None
        self.units = []
        self.cards = {}
        self.ui_q = queue.Queue()
        self.work_q = queue.Queue()
        self.next_poll = 0
        self.busy = threading.Lock()

        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.minsize(520, 300)
        try:
            ttk.Style().theme_use("vista")
        except tk.TclError:
            pass
        top = ttk.Frame(self.root, padding=(10, 8))
        top.pack(fill="x")
        ttk.Label(top, text="Daikin Onecta", font=("Segoe UI", 14, "bold")).pack(side="left")
        ttk.Button(top, text=tr("Settings"), command=lambda: SetupDialog(self)).pack(side="right")
        ttk.Button(top, text=tr("Refresh"), command=self.request_refresh).pack(side="right", padx=6)
        self.body = ttk.Frame(self.root, padding=10)
        self.body.pack(fill="both", expand=True)
        self.empty = ttk.Label(self.body, text="")
        self.empty.pack()
        self.status = ttk.Label(self.root, relief="sunken", anchor="w", padding=(6, 2))
        self.status.pack(fill="x", side="bottom")

        threading.Thread(target=self.worker, daemon=True).start()
        threading.Thread(target=self.scheduler, daemon=True).start()
        self.root.after(200, self.pump)
        if not self.ready():
            self.empty.config(text=tr("Not linked yet. Click 'Settings' to link your Daikin account."))
            self.root.after(300, lambda: SetupDialog(self))
        else:
            self.request_refresh()

    # ---- threading helpers ----
    def ui(self, fn, *a):
        self.ui_q.put((fn, a))

    def pump(self):
        try:
            while True:
                fn, a = self.ui_q.get_nowait()
                fn(*a)
        except queue.Empty:
            pass
        self.root.after(200, self.pump)

    def set_status(self, text):
        rate = ""
        if self.client.rate_day is not None:
            rate = tr("   |   Daikin commands left today: %s") % self.client.rate_day
        self.ui(self.status.config, {"text": text + rate})

    def log(self, msg):
        print(time.strftime("%H:%M:%S"), msg)

    def reset_domoticz(self):
        self.domo = None

    def request_refresh(self):
        self.work_q.put(("refresh", None))

    def write(self, unit, kind, value, label):
        self.work_q.put(("write", (unit, kind, value, label)))

    def scheduler(self):
        while True:
            time.sleep(10)
            if not self.ready():
                continue
            if time.time() >= self.next_poll:
                self.request_refresh()
                self.next_poll = time.time() + 60  # avoid queueing twice
            elif self.get_domo() and self.units:
                self.work_q.put(("domoticz", None))

    def worker(self):
        while True:
            job, arg = self.work_q.get()
            try:
                if job == "refresh":
                    self.do_refresh()
                elif job == "write":
                    self.do_write(*arg)
                elif job == "domoticz":
                    self.do_domoticz_changes()
            except oc.OnectaError as e:
                if e.status == 429:
                    try:
                        self.next_poll = time.time() + max(int(e.retry_after or 600), 60)
                    except ValueError:
                        self.next_poll = time.time() + 600
                self.set_status(tr("Error: %s") % e)
            except Exception as e:
                traceback.print_exc()
                self.set_status(tr("Error: %s") % e)

    @property
    def client(self):
        return self.domsrc if self.cfg["source"] == "domoticz" else self.daikin

    def ready(self):
        if self.cfg["source"] == "domoticz":
            return self.domsrc.authorized
        return self.cfg.authorized

    def get_domo(self):
        if self.cfg["source"] == "domoticz" or not self.cfg["domoticz_enabled"]:
            return None
        if self.domo is None:
            self.domo = oc.DomoticzSync(self.cfg, self.log)
        return self.domo

    def do_refresh(self):
        if not self.ready():
            return
        self.set_status(tr("Fetching…"))
        units = self.client.units()
        self.units = units
        if self.cfg["source"] == "domoticz":
            self.next_poll = time.time() + 30  # local, no Daikin limits
        else:
            self.next_poll = time.time() + max(MIN_POLL, int(self.cfg["poll_seconds"]))
        self.ui(self.render)
        msg = tr("Updated at %s") % time.strftime("%H:%M")
        d = self.get_domo()
        if d:
            try:
                d.push(units)
                msg += tr(" · Domoticz updated")
            except Exception as e:
                msg += tr(" · Domoticz error: %s") % e
        self.set_status(msg)

    def do_write(self, unit, kind, value, label):
        self.set_status(tr("Sending: %s…") % label)
        fn = {"power": self.client.set_power, "mode": self.client.set_mode,
              "setpoint": self.client.set_setpoint, "fan": self.client.set_fan}[kind]
        st = fn(unit, value)
        if kind == "mode" or self.cfg["source"] == "domoticz":
            # the setpoint belongs to the new mode: fetch fresh state soon
            self.next_poll = min(self.next_poll, time.time() + 90)
        self.ui(self.render)
        d = self.get_domo()
        if d:
            try:
                d.push([unit])
            except Exception:
                pass
        self.set_status("%s: %s" % (label, tr("done") if st in (200, 204) else tr("response %s") % st))

    def do_domoticz_changes(self):
        d = self.get_domo()
        if not d:
            return
        for unit, kind, value in d.changes(self.units):
            self.do_write(unit, kind, value, tr("From Domoticz: %s %s") % (unit["name"], kind))

    def render(self):
        if not self.units:
            self.empty.config(text=tr("No units found. Are you using the same account in the developer portal\n"
                                      "(same e-mail and sign-in method) as in the Onecta app?"))
            self.empty.pack()
            return
        self.empty.pack_forget()
        for u in self.units:
            card = self.cards.get(u["gid"])
            if card is None:
                card = UnitCard(self.body, self, u)
                card.pack(fill="x", pady=5)
                self.cards[u["gid"]] = card
            else:
                card.update_unit(u)


def main():
    App().root.mainloop()


if __name__ == "__main__":
    main()
