#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

class AbdouPlayWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Play — متجر تطبيقات أندرويد الخفيف")
        self.set_border_width(16)
        self.set_default_size(460, 280)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        title = Gtk.Label()
        title.set_markup("<b>متجر Abdou Play الخفيف (بديل Google Play لرام 1GB)</b>")
        vbox.pack_start(title, False, False, 0)

        desc = Gtk.Label(label="يدعم تثبيت تطبيقات أندرويد عبر F-Droid وAurora Store وملفات APK مباشرة.")
        desc.set_line_wrap(True)
        vbox.pack_start(desc, False, False, 0)

        btn_fdroid = Gtk.Button(label="فتح مستودع F-Droid (تطبيقات أندرويد مجانية وخفيفة)")
        btn_fdroid.connect("clicked", lambda _: subprocess.Popen(["chromium", "https://f-droid.org"]))
        vbox.pack_start(btn_fdroid, False, False, 0)

        btn_aurora = Gtk.Button(label="تحميل Aurora Store (واجهة شبيهة بـ Google Play)")
        btn_aurora.connect("clicked", lambda _: subprocess.Popen(["chromium", "https://auroraoss.com"]))
        vbox.pack_start(btn_aurora, False, False, 0)

        btn_install_apk = Gtk.Button(label="تثبيت ملف APK من جهازك عبر Waydroid")
        btn_install_apk.connect("clicked", self.on_install_apk)
        vbox.pack_start(btn_install_apk, False, False, 0)

        self.status = Gtk.Label(label="تأكد من تفعيل دعم الأندرويد من نافذة الدعم الثلاثي قبل التشغيل.")
        vbox.pack_start(self.status, False, False, 4)

    def on_install_apk(self, _):
        dialog = Gtk.FileChooserDialog(
            title="اختر ملف APK", parent=self, action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            apk_path = dialog.get_filename()
            subprocess.Popen(["sudo", "systemctl", "start", "waydroid-container"])
            subprocess.Popen(["waydroid", "app", "install", apk_path])
            self.status.set_text(f"جاري تثبيت: {apk_path}")
        dialog.destroy()

if __name__ == "__main__":
    win = AbdouPlayWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
