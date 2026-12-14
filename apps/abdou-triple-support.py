#!/usr/bin/env python3
import os
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS = b"""
window { background-color: #09090b; color: #f4f4f5; }
label { color: #f4f4f5; }
button { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 10px; padding: 8px 12px; font-weight: bold; }
button:hover { background: #dc2626; }
.title-lbl { color: #ef4444; font-size: 16px; font-weight: bold; }
"""

class TripleSupportWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS — Triple Support (Linux / Windows / Android)")
        self.set_border_width(18)
        self.set_default_size(500, 360)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        title = Gtk.Label(label="Abdou OS — Triple Support Engine")
        title.get_style_context().add_class("title-lbl")
        vbox.pack_start(title, False, False, 0)

        lbl = Gtk.Label(label="Linux is always ON. Toggle Windows (Wine) or Android (Waydroid) on demand:")
        lbl.set_line_wrap(True)
        vbox.pack_start(lbl, False, False, 0)

        # Windows (Wine) toggle
        win_box = Gtk.Box(spacing=10)
        win_box.pack_start(Gtk.Label(label="Windows Apps Support (.exe / Wine32+64):", xalign=0), True, True, 0)
        self.win_switch = Gtk.Switch()
        self.win_switch.set_active(self.is_wine_active())
        self.win_switch.connect("notify::active", self.on_win_toggle)
        win_box.pack_end(self.win_switch, False, False, 0)
        vbox.pack_start(win_box, False, False, 0)

        # Android (Waydroid) toggle
        and_box = Gtk.Box(spacing=10)
        and_box.pack_start(Gtk.Label(label="Android Apps Support (.apk / Waydroid):", xalign=0), True, True, 0)
        self.and_switch = Gtk.Switch()
        self.and_switch.set_active(self.is_waydroid_active())
        self.and_switch.connect("notify::active", self.on_and_toggle)
        and_box.pack_end(self.and_switch, False, False, 0)
        vbox.pack_start(and_box, False, False, 0)

        # Gaming Mouse & Keyboard Control
        game_box = Gtk.Box(spacing=10)
        game_box.pack_start(Gtk.Label(label="Game Control (Flat Aim + Touch-Mouse):", xalign=0), True, True, 0)
        self.game_switch = Gtk.Switch()
        self.game_switch.set_active(False)
        self.game_switch.connect("notify::active", self.on_game_toggle)
        game_box.pack_end(self.game_switch, False, False, 0)
        vbox.pack_start(game_box, False, False, 0)

        # Quick Action Buttons
        btn_row = Gtk.Box(spacing=8)
        btn_exe = Gtk.Button(label="Run Windows .exe")
        btn_exe.connect("clicked", self.on_run_exe)
        btn_row.pack_start(btn_exe, True, True, 0)

        btn_apk = Gtk.Button(label="Install Android .apk")
        btn_apk.connect("clicked", self.on_install_apk)
        btn_row.pack_start(btn_apk, True, True, 0)

        btn_ui = Gtk.Button(label="Launch Android UI")
        btn_ui.connect("clicked", self.on_launch_android_ui)
        btn_row.pack_start(btn_ui, True, True, 0)
        vbox.pack_start(btn_row, False, False, 4)

        pubg_btn = Gtk.Button(label="PUBG / Heavy Game Boost (Clear RAM + Waydroid + Max CPU)")
        pubg_btn.connect("clicked", self.on_pubg_boost)
        vbox.pack_start(pubg_btn, False, False, 2)

        self.status_lbl = Gtk.Label(label="Ready — Choose Windows (.exe) or Android (.apk) above.")
        self.status_lbl.set_line_wrap(True)
        vbox.pack_start(self.status_lbl, False, False, 6)

    def is_wine_active(self):
        return subprocess.run(["pgrep", "-x", "wineserver"]).returncode == 0

    def is_waydroid_active(self):
        return subprocess.run(["systemctl", "is-active", "--quiet", "waydroid-container"]).returncode == 0

    def on_win_toggle(self, switch, _):
        if switch.get_active():
            subprocess.Popen(["sh", "-c", "wineboot --init >/dev/null 2>&1 & wineserver -p"])
            self.status_lbl.set_text("Windows layer (Wine 32/64-bit) ENABLED. You can now run .exe files.")
        else:
            subprocess.run(["wineserver", "-k"], stderr=subprocess.DEVNULL)
            self.status_lbl.set_text("Windows layer STOPPED to save RAM.")

    def on_and_toggle(self, switch, _):
        if switch.get_active():
            if not os.path.exists("/var/lib/waydroid/waydroid.cfg"):
                subprocess.Popen([
                    "lxterminal", "--title=Abdou Android First-Time Setup",
                    "-e", "bash -c 'echo Initializing Abdou Android Engine...; sudo waydroid init -s VANILLA; sudo systemctl start waydroid-container; read -p Done_Press_Enter...'"
                ])
                self.status_lbl.set_text("First-time Android image setup opened in Terminal (requires Internet).")
            else:
                subprocess.Popen(["sudo", "systemctl", "start", "waydroid-container"])
                self.status_lbl.set_text("Android container (Waydroid) STARTED. Click 'Launch Android UI'.")
        else:
            subprocess.Popen(["sh", "-c", "waydroid session stop 2>/dev/null; sudo systemctl stop waydroid-container; pkill -f weston || true"])
            self.status_lbl.set_text("Android container STOPPED (~250MB RAM freed).")

    def on_launch_android_ui(self, _):
        if not os.path.exists("/var/lib/waydroid/waydroid.cfg"):
            self.status_lbl.set_text("Turn ON 'Android Apps Support' first to initialize the Android image.")
            return
        cmd = (
            "sudo systemctl start waydroid-container; "
            "if ! pgrep -x weston >/dev/null; then weston --width=1024 --height=680 & sleep 2; fi; "
            "WAYLAND_DISPLAY=wayland-1 waydroid show-full-ui &"
        )
        subprocess.Popen(["bash", "-c", cmd])
        self.status_lbl.set_text("Launching Android Full UI inside Weston window...")

    def on_run_exe(self, _):
        dialog = Gtk.FileChooserDialog(title="Select Windows .exe / .msi", parent=self, action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            exe_path = dialog.get_filename()
            subprocess.Popen(["wine", exe_path])
            self.status_lbl.set_text(f"Running via Wine: {os.path.basename(exe_path)}")
        dialog.destroy()

    def on_install_apk(self, _):
        dialog = Gtk.FileChooserDialog(title="Select Android .apk", parent=self, action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            apk_path = dialog.get_filename()
            subprocess.Popen(["bash", "-c", f"sudo systemctl start waydroid-container && waydroid app install '{apk_path}'"])
            self.status_lbl.set_text(f"Installing APK: {os.path.basename(apk_path)}")
        dialog.destroy()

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
        for svc in ("cups", "avahi-daemon"):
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
