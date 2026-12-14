#!/usr/bin/env python3
import os
import json
import subprocess
import psutil
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

THEME_FILE = os.path.expanduser("~/.abdou_theme.json")

class TopPhoneBarWindow(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.last_alert = False
        self.kbd_on = True
        self.focus_on = False
        self.last_net = psutil.net_io_counters()

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.set_border_width(4)
        self.add(box)

        self.ram_btn = Gtk.Button(label="RAM --%")
        self.ram_btn.set_tooltip_text("استهلاك الرام وحرارة المعالج — اضغط لتنظيف الرام وتسريع النظام")
        self.ram_btn.connect("clicked", lambda _: subprocess.Popen(["abdou-optimizer"]))
        box.pack_start(self.ram_btn, False, False, 0)

        self.net_lbl = Gtk.Label(label="0K/s")
        self.net_lbl.set_tooltip_text("سرعة تحميل الإنترنت المباشرة")
        box.pack_start(self.net_lbl, False, False, 4)

        btn_ai = Gtk.Button(label="AI")
        btn_ai.set_tooltip_text("Abdou AI — مساعدك الذكي للتحكم في النظام والدردشة")
        btn_ai.connect("clicked", lambda _: subprocess.Popen(["abdou-ai"]))
        box.pack_start(btn_ai, False, False, 0)

        btn_ctrl = Gtk.Button(label="Controls")
        btn_ctrl.set_tooltip_text("مركز التحكم السريع: واي فاي، بلوتوث، لغة النظام، والثيمات")
        btn_ctrl.connect("clicked", lambda _: subprocess.Popen(["abdou-control-center"]))
        box.pack_start(btn_ctrl, False, False, 0)

        self.focus_btn = Gtk.Button(label="Focus")
        self.focus_btn.set_tooltip_text("وضع التركيز والألعاب: ينظف الرام ويمنع الإشعارات وانطفاء الشاشة")
        self.focus_btn.connect("clicked", self.toggle_focus)
        box.pack_start(self.focus_btn, False, False, 0)

        btn_shot = Gtk.Button(label="Shot")
        btn_shot.set_tooltip_text("التقاط صورة للشاشة وحفظها على سطح المكتب")
        btn_shot.connect("clicked", lambda _: subprocess.Popen(["bash", "-c", "scrot ~/Desktop/AbdouShot_%Y%m%d_%H%M%S.png && notify-send 'Abdou OS' 'Screenshot saved to Desktop!'"]))
        box.pack_start(btn_shot, False, False, 0)

        btn_kbd = Gtk.Button(label="KBD")
        btn_kbd.set_tooltip_text("تشغيل أو إطفاء إضاءة لوحة المفاتيح")
        btn_kbd.connect("clicked", self.toggle_kbd)
        box.pack_start(btn_kbd, False, False, 0)

        btn_sleep = Gtk.Button(label="Sleep")
        btn_sleep.set_tooltip_text("وضع السكون (Sleep): إطفاء الشاشة مؤقتاً مع حفظ عملك")
        btn_sleep.connect("clicked", lambda _: subprocess.Popen(["systemctl", "suspend"]))
        box.pack_start(btn_sleep, False, False, 0)

        btn_rst = Gtk.Button(label="Restart")
        btn_rst.set_tooltip_text("إعادة تشغيل الكمبيوتر")
        btn_rst.connect("clicked", lambda _: subprocess.Popen(["systemctl", "reboot"]))
        box.pack_start(btn_rst, False, False, 0)

        btn_off = Gtk.Button(label="Off")
        btn_off.set_tooltip_text("إيقاف تشغيل الكمبيوتر بالكامل")
        btn_off.connect("clicked", lambda _: subprocess.Popen(["systemctl", "poweroff"]))
        box.pack_start(btn_off, False, False, 0)

        self.css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self.css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.update_pill()
        GLib.timeout_add_seconds(2, self.update_pill)
        self.connect("realize", self.center_top)

    def center_top(self, _):
        screen = Gdk.Screen.get_default()
        sw = screen.get_width()
        w, _ = self.get_size()
        self.move(max(0, (sw - max(w, 540)) // 2), 2)

    def get_accent(self):
        try:
            if os.path.exists(THEME_FILE):
                return json.load(open(THEME_FILE)).get("accent", "#dc2626")
        except Exception:
            pass
        return "#dc2626"

    def toggle_kbd(self, _):
        self.kbd_on = not self.kbd_on
        subprocess.run(["xset", "led" if self.kbd_on else "-led", "3"], stderr=subprocess.DEVNULL)

    def toggle_focus(self, _):
        self.focus_on = not self.focus_on
        if self.focus_on:
            subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"], stderr=subprocess.DEVNULL)
            subprocess.run(["xset", "s", "off", "-dpms"], stderr=subprocess.DEVNULL)
            subprocess.run(["dunstctl", "set-paused", "true"], stderr=subprocess.DEVNULL)
            self.focus_btn.set_label("Focus:ON")
        else:
            subprocess.run(["xset", "s", "on", "+dpms"], stderr=subprocess.DEVNULL)
            subprocess.run(["dunstctl", "set-paused", "false"], stderr=subprocess.DEVNULL)
            self.focus_btn.set_label("Focus")

    def get_heaviest_proc(self):
        top = ("", 0)
        for p in psutil.process_iter(["name", "memory_info"]):
            try:
                mb = p.info["memory_info"].rss // (1024 * 1024)
                if mb > top[1] and p.info["name"] not in ("systemd", "Xorg", "openbox"):
                    top = (p.info["name"], mb)
            except Exception:
                pass
        return top

    def update_pill(self):
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent()
        load = max(mem.percent, cpu)
        if load < 50:
            color = self.get_accent()
            self.last_alert = False
        elif load < 70:
            color = "#f59e0b"
            self.last_alert = False
        else:
            color = "#ef4444"
            if not self.last_alert:
                self.last_alert = True
                name, mb = self.get_heaviest_proc()
                if name:
                    subprocess.Popen(["notify-send", "Abdou OS RAM Alert", f"High usage ({int(load)}%)! Top app: {name} ({mb} MB)."])

        # Live Net Speed
        now_net = psutil.net_io_counters()
        rx_s = max(0, (now_net.bytes_recv - self.last_net.bytes_recv) // 2)
        self.last_net = now_net
        if rx_s >= 1024 * 1024:
            self.net_lbl.set_markup(f"<span size='small' foreground='#10b981'>↓{rx_s/(1024*1024):.1f}M/s</span>")
        else:
            self.net_lbl.set_markup(f"<span size='small' foreground='#a1a1aa'>↓{rx_s//1024}K/s</span>")

        temp_str = ""
        try:
            temps = psutil.sensors_temperatures()
            for key in ("coretemp", "k10temp", "acpitz"):
                if key in temps and temps[key]:
                    temp_str = f" {int(temps[key][0].current)}°C"
                    break
        except Exception:
            pass
        self.ram_btn.set_label(f"RAM {int(mem.percent)}%{temp_str}")
        css = f"""
        window {{ background: #09090b; border: 2px solid {color}; border-radius: 16px; }}
        button {{ background: #18181b; color: white; font-size: 11px; font-weight: bold; border-radius: 10px; padding: 3px 7px; border: 1px solid #3f3f46; }}
        button:hover {{ background: {color}; }}
        """
        self.css_provider.load_from_data(css.encode())
        return True

if __name__ == "__main__":
    win = TopPhoneBarWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
