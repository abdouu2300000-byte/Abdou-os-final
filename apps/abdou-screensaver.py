#!/usr/bin/env python3
import time
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

class AbdouScreensaver(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS Screensaver")
        self.fullscreen()
        self.set_keep_above(True)

        css = Gtk.CssProvider()
        css.load_from_data(b"window { background-color: #09090b; } label { color: #f4f4f5; }")
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        vbox.set_valign(Gtk.Align.CENTER)
        vbox.set_halign(Gtk.Align.CENTER)
        self.add(vbox)

        logo = Gtk.Label()
        logo.set_markup("<span size='72000' weight='bold' foreground='#dc2626'>A</span>")
        vbox.pack_start(logo, False, False, 0)

        self.clock_lbl = Gtk.Label()
        vbox.pack_start(self.clock_lbl, False, False, 0)

        hint = Gtk.Label()
        hint.set_markup("<span size='12000' foreground='#a1a1aa'>Abdou OS Screensaver • Move mouse or press any key to wake</span>")
        vbox.pack_start(hint, False, False, 8)

        self.connect("key-press-event", lambda *_: Gtk.main_quit())
        self.connect("button-press-event", lambda *_: Gtk.main_quit())
        self.connect("motion-notify-event", lambda *_: Gtk.main_quit())
        self.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.KEY_PRESS_MASK)

        self.update_clock()
        GLib.timeout_add_seconds(1, self.update_clock)

    def update_clock(self):
        self.clock_lbl.set_markup(f"<span size='28000' weight='bold'>{time.strftime('%H:%M:%S')}</span>")
        return True

if __name__ == "__main__":
    win = AbdouScreensaver()
    win.show_all()
    Gtk.main()
