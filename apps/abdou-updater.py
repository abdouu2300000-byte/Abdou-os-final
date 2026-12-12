#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

class UpdaterWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS — Drivers & System Updater")
        self.set_border_width(16)
        self.set_default_size(430, 190)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        lbl = Gtk.Label(label="Check for missing hardware drivers and system updates with one click:")
        lbl.set_line_wrap(True)
        vbox.pack_start(lbl, False, False, 0)

        btn = Gtk.Button(label="Update System & Install Missing Firmware/Drivers")
        btn.connect("clicked", self.on_update)
        vbox.pack_start(btn, False, False, 4)

        self.status = Gtk.Label(label="Ready.")
        vbox.pack_start(self.status, False, False, 0)

    def on_update(self, _):
        self.status.set_text("Opening terminal to update packages and drivers...")
        subprocess.Popen([
            "xfce4-terminal", "-e",
            "bash -c 'sudo apt-get update && sudo apt-get install -y firmware-linux-free && sudo apt-get upgrade -y; echo Done! Press Enter...; read'"
        ])

if __name__ == "__main__":
    win = UpdaterWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
