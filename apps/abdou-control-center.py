#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

class ControlCenterWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS — Quick Control Center")
        self.set_border_width(14)
        self.set_default_size(340, 290)
        self.night_on = False

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        vbox.pack_start(grid, False, False, 0)

        wifi_btn = Gtk.Button(label="Wi-Fi Toggle")
        wifi_btn.connect("clicked", self.toggle_wifi)
        grid.attach(wifi_btn, 0, 0, 1, 1)

        bt_btn = Gtk.Button(label="Bluetooth Toggle")
        bt_btn.connect("clicked", self.toggle_bt)
        grid.attach(bt_btn, 1, 0, 1, 1)

        night_btn = Gtk.Button(label="Night Light (Eye Care)")
        night_btn.connect("clicked", self.toggle_night)
        grid.attach(night_btn, 0, 1, 1, 1)

        opt_btn = Gtk.Button(label="RAM Optimizer")
        opt_btn.connect("clicked", lambda _: subprocess.Popen(["abdou-optimizer"]))
        grid.attach(opt_btn, 1, 1, 1, 1)

        vbox.pack_start(Gtk.Label(label="Volume (%)"), False, False, 0)
        vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        vol_scale.set_value(80)
        vol_scale.connect("value-changed", lambda w: subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(w.get_value())}%"]))
        vbox.pack_start(vol_scale, False, False, 0)

        vbox.pack_start(Gtk.Label(label="Screen Brightness (%)"), False, False, 0)
        br_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 5)
        br_scale.set_value(100)
        br_scale.connect("value-changed", self.on_brightness)
        vbox.pack_start(br_scale, False, False, 0)

        self.status = Gtk.Label(label="Ready")
        vbox.pack_start(self.status, False, False, 2)

    def toggle_wifi(self, _):
        out = subprocess.getoutput("nmcli radio wifi").strip()
        new_state = "off" if out == "enabled" else "on"
        subprocess.run(["nmcli", "radio", "wifi", new_state])
        self.status.set_text(f"Wi-Fi: {new_state.upper()}")

    def toggle_bt(self, _):
        active = subprocess.run(["systemctl", "is-active", "--quiet", "bluetooth"]).returncode == 0
        cmd = "stop" if active else "start"
        subprocess.run(["sudo", "systemctl", cmd, "bluetooth"])
        self.status.set_text(f"Bluetooth: {'OFF' if active else 'ON'}")

    def toggle_night(self, _):
        self.night_on = not self.night_on
        if self.night_on:
            subprocess.Popen(["redshift", "-P", "-O", "4200"])
            self.status.set_text("Night Light: ON (4200K)")
        else:
            subprocess.Popen(["redshift", "-x"])
            self.status.set_text("Night Light: OFF")

    def on_brightness(self, w):
        val = round(w.get_value() / 100.0, 2)
        out = subprocess.getoutput("xrandr | awk '/ connected/{print $1; exit}'").strip()
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--brightness", str(val)])

if __name__ == "__main__":
    win = ControlCenterWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
