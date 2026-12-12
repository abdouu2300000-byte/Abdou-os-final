#!/usr/bin/env python3
import subprocess
import psutil
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

class RamPillWindow(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_default_size(96, 50)
        self.move(10, 300)
        self.last_alert = False

        self.btn = Gtk.Button(label="RAM: --%")
        self.btn.connect("clicked", lambda _: subprocess.Popen(["abdou-optimizer"]))
        self.add(self.btn)

        self.css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self.css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.update_pill()
        GLib.timeout_add_seconds(2, self.update_pill)

    def get_heaviest_proc(self):
        top = ("", 0)
        for p in psutil.process_iter(["name", "memory_info"]):
            try:
                mb = p.info["memory_info"].rss // (1024 * 1024)
                if mb > top[1] and p.info["name"] not in ("systemd", "Xorg", "xfwm4"):
                    top = (p.info["name"], mb)
            except Exception:
                pass
        return top

    def update_pill(self):
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent()
        load = max(mem.percent, cpu)
        if load < 50:
            color, word = "#10b981", "Excellent"
            self.last_alert = False
        elif load < 70:
            color, word = "#f59e0b", "Moderate"
            self.last_alert = False
        else:
            color, word = "#ef4444", "HIGH!"
            if not self.last_alert:
                self.last_alert = True
                name, mb = self.get_heaviest_proc()
                if name:
                    subprocess.Popen(["notify-send", "Abdou OS RAM Alert", f"High usage ({int(load)}%)! Top app: {name} ({mb} MB). Click RAM Pill to close it."])
        temp_str = ""
        try:
            temps = psutil.sensors_temperatures()
            for key in ("coretemp", "k10temp", "acpitz"):
                if key in temps and temps[key]:
                    temp_str = f" | {int(temps[key][0].current)}°C"
                    break
        except Exception:
            pass
        self.btn.set_label(f"RAM {int(mem.percent)}%{temp_str}\n{word}")
        css = f"button {{ background: {color}; color: white; font-weight: bold; border-radius: 10px; padding: 4px; }}"
        self.css_provider.load_from_data(css.encode())
        return True

if __name__ == "__main__":
    win = RamPillWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
