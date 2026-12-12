#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

class UsbWriterWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou USB ISO Writer")
        self.set_border_width(16)
        self.set_default_size(440, 220)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        vbox.pack_start(Gtk.Label(label="Select an ISO file and target USB device (e.g. /dev/sdb):"), False, False, 0)

        self.iso_btn = Gtk.FileChooserButton(title="Choose ISO File", action=Gtk.FileChooserAction.OPEN)
        vbox.pack_start(self.iso_btn, False, False, 0)

        self.dev_combo = Gtk.ComboBoxText()
        out = subprocess.getoutput("lsblk -d -n -p -o NAME,SIZE,TRAN | grep usb || true").strip()
        if out:
            for line in out.splitlines():
                self.dev_combo.append_text(line.split()[0] + " (" + " ".join(line.split()[1:]) + ")")
            self.dev_combo.set_active(0)
        else:
            self.dev_combo.append_text("No USB drive detected")
            self.dev_combo.set_active(0)
        vbox.pack_start(self.dev_combo, False, False, 0)

        write_btn = Gtk.Button(label="Flash ISO to USB Drive")
        write_btn.connect("clicked", self.on_flash)
        vbox.pack_start(write_btn, False, False, 4)

        self.status = Gtk.Label(label="Warning: Flashing erases all data on the selected USB drive.")
        vbox.pack_start(self.status, False, False, 0)

    def on_flash(self, _):
        iso = self.iso_btn.get_filename()
        dev_text = self.dev_combo.get_active_text() or ""
        if not iso or not dev_text.startswith("/dev/"):
            self.status.set_text("Please select both a valid ISO file and a USB drive.")
            return
        dev = dev_text.split()[0]
        self.status.set_text(f"Flashing {iso} to {dev}...")
        subprocess.Popen([
            "xfce4-terminal", "-e",
            f"bash -c 'sudo dd if=\"{iso}\" of=\"{dev}\" bs=4M status=progress conv=fsync; echo Done! Press Enter...; read'"
        ])

if __name__ == "__main__":
    win = UsbWriterWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
