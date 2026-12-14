#!/usr/bin/env python3
import os
import time
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

CSS = b"""
window { background-color: #09090b; color: #f4f4f5; border-top: 2px solid #dc2626; }
button { background: #18181b; color: #ffffff; border: 1px solid #27272a; border-radius: 8px; padding: 4px 10px; font-weight: bold; }
button:hover { background: #dc2626; border-color: #ef4444; }
.start-btn { background: linear-gradient(135deg, #dc2626, #7f1d1d); border: 1px solid #ef4444; color: #ffffff; padding: 4px 14px; }
.win-btn { background: #18181b; border: 1px solid #3f3f46; font-weight: normal; }
.menu-win { background-color: #09090b; border: 2px solid #dc2626; border-radius: 12px; }
entry { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 8px; padding: 6px; }
"""

MENU_APPS = [
    ("Abdou AI Assistant — المساعد الذكي وصديقك", "system-search", "abdou-ai"),
    ("Cybromium Browser", "web-browser", "chromium --no-first-run --enable-low-end-device-mode --process-per-site file:///usr/share/abdou-os/start.html"),
    ("My Computer (All Disks)", "drive-harddisk", "pcmanfm computer:///"),
    ("Abdou Store (Apps)", "system-software-install", "abdou-play"),
    ("Triple Support (Win/Android)", "applications-other", "abdou-triple-support"),
    ("Quick Control Center", "preferences-system", "abdou-control-center"),
    ("RAM & System Optimizer", "utilities-system-monitor", "abdou-optimizer"),
    ("Abdou Camera — تشغيل الكاميرا", "camera-web", "guvcview"),
    ("Screen Resolution", "video-display", "arandr"),
    ("Terminal (Abdou Shell)", "utilities-terminal", "lxterminal"),
    ("Install Abdou OS to Disk", "drive-harddisk", "sudo calamares"),
]

class StartMenuPopup(Gtk.Window):
    def __init__(self, parent_bar):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_default_size(340, 440)
        self.get_style_context().add_class("menu-win")
        self.parent_bar = parent_bar

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        vbox.set_border_width(12)
        self.add(vbox)

        hdr = Gtk.Label()
        hdr.set_markup("<span size='large' weight='bold' foreground='#ef4444'>Abdou OS</span>  <span size='small' foreground='#a1a1aa'>Start Menu</span>")
        vbox.pack_start(hdr, False, False, 0)

        self.search = Gtk.Entry()
        self.search.set_placeholder_text("Search apps...")
        self.search.connect("changed", self.refresh_list)
        vbox.pack_start(self.search, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        scroll.add(self.list_box)
        vbox.pack_start(scroll, True, True, 0)

        pwr = Gtk.Box(spacing=6)
        for lbl, cmd in [("Sleep", "systemctl suspend"), ("Restart", "systemctl reboot"), ("Shutdown", "systemctl poweroff")]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", lambda _, c=cmd: subprocess.Popen(c.split()))
            pwr.pack_start(b, True, True, 0)
        vbox.pack_end(pwr, False, False, 0)

        self.refresh_list()
        self.connect("focus-out-event", lambda *_: self.hide())

    def refresh_list(self, *_):
        for child in self.list_box.get_children():
            self.list_box.remove(child)
        q = self.search.get_text().strip().lower()
        for name, icon_name, cmd in MENU_APPS:
            if q and q not in name.lower():
                continue
            btn = Gtk.Button()
            row = Gtk.Box(spacing=8)
            img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
            row.pack_start(img, False, False, 0)
            row.pack_start(Gtk.Label(label=name, xalign=0), True, True, 0)
            btn.add(row)
            btn.connect("clicked", self.launch, cmd)
            self.list_box.pack_start(btn, False, False, 0)
        self.list_box.show_all()

    def launch(self, _, cmd):
        self.hide()
        subprocess.Popen(["bash", "-c", cmd])

class AbdouTaskbar(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.screen = Gdk.Screen.get_default()
        self.sw = self.screen.get_width()
        self.sh = self.screen.get_height()
        self.bar_h = 44
        self.set_default_size(self.sw, self.bar_h)
        self.move(0, self.sh - self.bar_h)

        self.start_menu = StartMenuPopup(self)
        self.langs = ["us", "ara", "fr"]
        self.lang_idx = 0

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hbox.set_border_width(4)
        self.add(hbox)

        # Start Button
        start_btn = Gtk.Button(label="A  Start")
        start_btn.get_style_context().add_class("start-btn")
        start_btn.set_tooltip_text("قائمة ابدأ Abdou OS — تصفح كل التطبيقات والإعدادات")
        start_btn.connect("clicked", self.toggle_start)
        hbox.pack_start(start_btn, False, False, 0)

        # Pinned Quick Apps
        pinned = [
            ("system-search", "Abdou AI", "abdou-ai"),
            ("web-browser", "Browser", "chromium --no-first-run --enable-low-end-device-mode file:///usr/share/abdou-os/start.html"),
            ("drive-harddisk", "Disks", "pcmanfm computer:///"),
            ("system-software-install", "Store", "abdou-play"),
            ("applications-other", "Win/And", "abdou-triple-support"),
            ("utilities-terminal", "CMD", "lxterminal"),
        ]
        for icon_name, tip, cmd in pinned:
            b = Gtk.Button()
            tips_ar = {"Abdou AI": "Abdou AI — المساعد الذكي", "Browser": "متصفح Cybromium الخفيف", "Disks": "أقراص الكمبيوتر (C: و D: و F:)", "Store": "متجر Abdou Store (لينكس/أندرويد/ويندوز)", "Win/And": "تشغيل برامج ويندوز وأندرويد", "CMD": "الطرفية (موجه الأوامر)"}
            b.set_tooltip_text(tips_ar.get(tip, tip))
            b.add(Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.LARGE_TOOLBAR))
            b.connect("clicked", lambda _, c=cmd: subprocess.Popen(["bash", "-c", c]))
            hbox.pack_start(b, False, False, 0)

        # Open Windows Area
        self.win_box = Gtk.Box(spacing=4)
        hbox.pack_start(self.win_box, True, True, 4)

        # Right Tray: Language, Controls, Clock
        self.lang_btn = Gtk.Button(label="EN")
        self.lang_btn.set_tooltip_text("تبديل لغة الكتابة (إنجليزي / عربي / فرنسي) — أو اضغط Alt+Shift")
        self.lang_btn.connect("clicked", self.cycle_lang)
        hbox.pack_end(self.lang_btn, False, False, 0)

        ctrl_btn = Gtk.Button(label="Controls")
        ctrl_btn.set_tooltip_text("فتح مركز التحكم وتغيير لغة النظام بالكامل")
        ctrl_btn.connect("clicked", lambda _: subprocess.Popen(["abdou-control-center"]))
        hbox.pack_end(ctrl_btn, False, False, 0)

        self.clock_lbl = Gtk.Label(label="--:--")
        hbox.pack_end(self.clock_lbl, False, False, 8)

        self.update_status()
        GLib.timeout_add_seconds(2, self.update_status)

    def toggle_start(self, _):
        if self.start_menu.get_visible():
            self.start_menu.hide()
        else:
            self.start_menu.move(6, self.sh - self.bar_h - 446)
            self.start_menu.show_all()
            self.start_menu.search.grab_focus()

    def cycle_lang(self, _):
        self.lang_idx = (self.lang_idx + 1) % len(self.langs)
        code = self.langs[self.lang_idx]
        subprocess.run(["setxkbmap", code], stderr=subprocess.DEVNULL)
        names = {"us": "EN", "ara": "AR", "fr": "FR"}
        self.lang_btn.set_label(names[code])

    def update_status(self):
        self.clock_lbl.set_markup(f"<b>{time.strftime('%H:%M')}</b>  <span size='small'>{time.strftime('%Y-%m-%d')}</span>")
        # Refresh open windows via wmctrl
        for child in self.win_box.get_children():
            self.win_box.remove(child)
        out = subprocess.getoutput("wmctrl -l 2>/dev/null")
        for line in out.splitlines():
            parts = line.split(None, 3)
            if len(parts) == 4:
                wid, _, _, title = parts
                if any(skip in title for skip in ("abdou-taskbar", "abdou-ram-pill", "pcmanfm", "StartMenuPopup")):
                    continue
                short = (title[:18] + "..") if len(title) > 20 else title
                wb = Gtk.Button(label=short)
                wb.get_style_context().add_class("win-btn")
                wb.connect("clicked", lambda _, w=wid: subprocess.Popen(["wmctrl", "-ia", w]))
                self.win_box.pack_start(wb, False, False, 0)
        self.win_box.show_all()
        return True

if __name__ == "__main__":
    bar = AbdouTaskbar()
    bar.connect("destroy", Gtk.main_quit)
    bar.show_all()
    Gtk.main()
