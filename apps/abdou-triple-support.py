#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

class TripleSupportWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS — Triple Support")
        self.set_border_width(16)
        self.set_default_size(440, 230)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        lbl = Gtk.Label(label="Linux apps are always active. Toggle Windows & Android layers on demand to save 1GB RAM:")
        lbl.set_line_wrap(True)
        vbox.pack_start(lbl, False, False, 0)

        # Windows (Wine) toggle — OFF by default on boot
        win_box = Gtk.Box(spacing=10)
        win_box.pack_start(Gtk.Label(label="Windows Apps Support (.exe / Wine):"), True, True, 0)
        self.win_switch = Gtk.Switch()
        self.win_switch.set_active(self.is_wine_active())
        self.win_switch.connect("notify::active", self.on_win_toggle)
        win_box.pack_end(self.win_switch, False, False, 0)
        vbox.pack_start(win_box, False, False, 0)

        # Android (Waydroid) toggle — OFF by default on boot
        and_box = Gtk.Box(spacing=10)
        and_box.pack_start(Gtk.Label(label="Android Apps Support (.apk / Waydroid):"), True, True, 0)
        self.and_switch = Gtk.Switch()
        self.and_switch.set_active(self.is_waydroid_active())
        self.and_switch.connect("notify::active", self.on_and_toggle)
        and_box.pack_end(self.and_switch, False, False, 0)
        vbox.pack_start(and_box, False, False, 0)

        # Gaming Mouse & Keyboard Control for Android/PC Games
        game_box = Gtk.Box(spacing=10)
        game_box.pack_start(Gtk.Label(label="Game Control (Mouse Touch + Flat Aim + WASD):"), True, True, 0)
        self.game_switch = Gtk.Switch()
        self.game_switch.set_active(False)
        self.game_switch.connect("notify::active", self.on_game_toggle)
        game_box.pack_end(self.game_switch, False, False, 0)
        vbox.pack_start(game_box, False, False, 0)

        pubg_btn = Gtk.Button(label="PUBG / Heavy Game Boost (Waydroid + Mouse/KB + Max CPU)")
        pubg_btn.connect("clicked", self.on_pubg_boost)
        vbox.pack_start(pubg_btn, False, False, 2)

        self.status_lbl = Gtk.Label(label="Mode: Ultra-Light (Linux only — Windows & Android OFF)")
        vbox.pack_start(self.status_lbl, False, False, 6)

    def is_wine_active(self):
        return subprocess.run(["pgrep", "-x", "wineserver"]).returncode == 0

    def is_waydroid_active(self):
        return subprocess.run(["systemctl", "is-active", "--quiet", "waydroid-container"]).returncode == 0

    def on_win_toggle(self, switch, _):
        if switch.get_active():
            subprocess.Popen(["wineserver", "-p"])
            self.status_lbl.set_text("Windows layer (Wine) ENABLED.")
        else:
            subprocess.run(["wineserver", "-k"], stderr=subprocess.DEVNULL)
            self.status_lbl.set_text("Windows layer STOPPED to save RAM.")

    def on_and_toggle(self, switch, _):
        if switch.get_active():
            subprocess.Popen(["sudo", "systemctl", "start", "waydroid-container"])
            self.status_lbl.set_text("Starting Android container (Waydroid)...")
        else:
            subprocess.Popen(["sudo", "systemctl", "stop", "waydroid-container"])
            self.status_lbl.set_text("Android container STOPPED (~250MB RAM freed).")

    def on_game_toggle(self, switch, _):
        if switch.get_active():
            subprocess.run(["xset", "m", "0", "0"], stderr=subprocess.DEVNULL)
            subprocess.Popen(["sudo", "waydroid", "prop", "set", "persist.waydroid.fake_touch", "*"])
            self.status_lbl.set_text("Game Control ON: Flat mouse aim + Android touch-mouse enabled.")
        else:
            subprocess.run(["xset", "m", "default"], stderr=subprocess.DEVNULL)
            self.status_lbl.set_text("Game Control OFF: Normal desktop mouse.")

    def on_pubg_boost(self, _):
        subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"], stderr=subprocess.DEVNULL)
        for svc in ("cups", "bluetooth", "avahi-daemon"):
            subprocess.run(["sudo", "systemctl", "stop", svc], stderr=subprocess.DEVNULL)
        subprocess.run(["xset", "m", "0", "0"], stderr=subprocess.DEVNULL)
        subprocess.Popen(["sudo", "systemctl", "start", "waydroid-container"])
        subprocess.Popen(["sudo", "waydroid", "prop", "set", "persist.waydroid.fake_touch", "*"])
        self.status_lbl.set_text("PUBG Boost ON: Caches cleared, Waydroid & Mouse/KB active!")

if __name__ == "__main__":
    win = TripleSupportWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
