#!/usr/bin/env python3
import os
import json
import threading
import urllib.request
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

CSS = b"""
window { background-color: #09090b; color: #f4f4f5; }
label { color: #f4f4f5; }
notebook tab { background: #18181b; color: #a1a1aa; padding: 8px 16px; font-weight: bold; }
notebook tab:checked { background: #dc2626; color: #ffffff; }
button { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 8px; padding: 6px 12px; font-weight: bold; }
button:hover { background: #dc2626; }
.card { background: #18181b; border: 1px solid #27272a; border-radius: 10px; padding: 10px; }
"""

LINUX_APPS = [
    ("Firefox Web Browser", "Fast open-source browser", "firefox-esr"),
    ("GIMP Image Editor", "Photo editing & graphic design", "gimp"),
    ("LibreOffice Writer", "Full Word/DOCX document suite", "libreoffice-writer"),
    ("Geany Code Editor", "Lightweight fast IDE for coding", "geany"),
    ("qBittorrent", "Fast lightweight torrent client", "qbittorrent"),
    ("Audacity", "Audio recording & editing", "audacity"),
    ("OBS Studio", "Screen recording & streaming", "obs-studio"),
]

ANDROID_APPS = [
    ("F-Droid Store", "Open-source Android app store", "https://f-droid.org/F-Droid.apk"),
    ("Aurora Store", "Google Play client without account", "https://auroraoss.com/downloads/AuroraStore/Release/AuroraStore-release.apk"),
    ("Termux", "Powerful Android Linux terminal", "https://f-droid.org/repo/com.termux_1020.apk"),
    ("NewPipe", "Lightweight YouTube without ads", "https://f-droid.org/repo/org.schabi.newpipe_999.apk"),
    ("VLC for Android", "Play any video format on Android", "https://get.videolan.org/vlc-android/3.5.4/VLC-Android-3.5.4-arm64-v8a.apk"),
]

WINDOWS_APPS = [
    ("7-Zip (Windows)", "Fast archive extractor via Wine", "https://www.7-zip.org/a/7z2408-x64.exe"),
    ("Notepad++ (Windows)", "Lightweight Windows code editor", "https://github.com/notepad-plus-plus/notepad-plus-plus/releases/download/v8.6.9/npp.8.6.9.Installer.x64.exe"),
    ("PuTTY (Windows)", "SSH & Telnet client via Wine", "https://the.earth.li/~sgtatham/putty/latest/w64/putty-64bit-0.81-installer.msi"),
]

class AbdouStoreWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Store — Cloud App Center (Linux • Android • Windows)")
        self.set_border_width(14)
        self.set_default_size(640, 480)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        # Top header + Cloud Status
        hdr = Gtk.Box(spacing=10)
        title = Gtk.Label()
        title.set_markup("<span size='large' weight='bold' foreground='#ef4444'>Abdou Store</span>  <span>— Linux • Android • Windows</span>")
        hdr.pack_start(title, False, False, 0)

        self.cloud_lbl = Gtk.Label(label="Checking Cloud...")
        hdr.pack_end(self.cloud_lbl, False, False, 0)
        vbox.pack_start(hdr, False, False, 0)

        # 3-Tab Notebook
        notebook = Gtk.Notebook()
        vbox.pack_start(notebook, True, True, 0)

        notebook.append_page(self.build_list(LINUX_APPS, "linux"), Gtk.Label(label="Linux Apps"))
        notebook.append_page(self.build_list(ANDROID_APPS, "android"), Gtk.Label(label="Android (.apk)"))
        notebook.append_page(self.build_list(WINDOWS_APPS, "windows"), Gtk.Label(label="Windows (.exe)"))

        # Bottom local APK/EXE bar
        bot = Gtk.Box(spacing=8)
        btn_apk = Gtk.Button(label="Install Local .apk")
        btn_apk.connect("clicked", self.on_local_apk)
        bot.pack_start(btn_apk, True, True, 0)

        btn_refresh = Gtk.Button(label="Sync Cloud Catalog")
        btn_refresh.connect("clicked", lambda _: self.check_cloud())
        bot.pack_start(btn_refresh, True, True, 0)
        vbox.pack_start(bot, False, False, 0)

        self.status = Gtk.Label(label="Ready.")
        vbox.pack_start(self.status, False, False, 2)
        self.check_cloud()

    def build_list(self, items, kind):
        scroll = Gtk.ScrolledWindow()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(8)
        for name, desc, target in items:
            row = Gtk.Box(spacing=10)
            row.get_style_context().add_class("card")
            txt = Gtk.Label(xalign=0)
            txt.set_markup(f"<b>{name}</b>\n<span size='small' foreground='#a1a1aa'>{desc}</span>")
            row.pack_start(txt, True, True, 0)
            btn = Gtk.Button(label="Install")
            btn.connect("clicked", self.on_install, name, target, kind)
            row.pack_end(btn, False, False, 0)
            box.pack_start(row, False, False, 0)
        scroll.add(box)
        return scroll

    def check_cloud(self):
        self.cloud_lbl.set_text("Connecting to Cloud...")
        def worker():
            try:
                urllib.request.urlopen("https://deb.debian.org", timeout=4)
                GLib.idle_add(self.cloud_lbl.set_markup, "<span foreground='#10b981'><b>Cloud Connected</b></span>")
            except Exception:
                GLib.idle_add(self.cloud_lbl.set_markup, "<span foreground='#f59e0b'><b>Offline (Connect Wi-Fi to Download)</b></span>")
        threading.Thread(target=worker, daemon=True).start()

    def on_install(self, _, name, target, kind):
        if kind == "linux":
            subprocess.Popen([
                "lxterminal", f"--title=Installing {name}",
                "-e", f"bash -c 'sudo apt-get update && sudo apt-get install -y {target}; read -p Done_Press_Enter...'"
            ])
            self.status.set_text(f"Installing Linux app: {name}...")
        elif kind == "android":
            cmd = (
                f"echo 'Downloading {name} from Cloud...'; "
                f"curl -L -o /tmp/app.apk '{target}' && "
                f"sudo systemctl start waydroid-container && "
                f"waydroid app install /tmp/app.apk; "
                f"read -p Done_Press_Enter..."
            )
            subprocess.Popen(["lxterminal", f"--title=Installing {name}", "-e", f"bash -c \"{cmd}\""])
            self.status.set_text(f"Downloading & installing Android APK: {name}...")
        elif kind == "windows":
            ext = ".msi" if target.endswith(".msi") else ".exe"
            cmd = (
                f"echo 'Downloading {name} from Cloud...'; "
                f"curl -L -o /tmp/winapp{ext} '{target}' && "
                f"wine /tmp/winapp{ext}; "
                f"read -p Done_Press_Enter..."
            )
            subprocess.Popen(["lxterminal", f"--title=Installing {name}", "-e", f"bash -c \"{cmd}\""])
            self.status.set_text(f"Downloading & launching Windows app via Wine: {name}...")

    def on_local_apk(self, _):
        dialog = Gtk.FileChooserDialog(title="Select APK File", parent=self, action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            apk = dialog.get_filename()
            subprocess.Popen(["bash", "-c", f"sudo systemctl start waydroid-container && waydroid app install '{apk}'"])
            self.status.set_text(f"Installing {os.path.basename(apk)}...")
        dialog.destroy()

if __name__ == "__main__":
    win = AbdouStoreWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
