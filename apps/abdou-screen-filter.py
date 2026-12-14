#!/usr/bin/env python3
import sys
import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

# Usage: abdou-screen-filter <brightness_0.3_to_1.0> <night_0_or_1>
brightness = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
night = int(sys.argv[2]) if len(sys.argv) > 2 else 0

if brightness >= 0.99 and night == 0:
    sys.exit(0)

win = Gtk.Window(type=Gtk.WindowType.POPUP)
win.set_app_paintable(True)
screen = win.get_screen()
visual = screen.get_rgba_visual()
if visual:
    win.set_visual(visual)

win.set_default_size(screen.get_width(), screen.get_height())
win.move(0, 0)
win.set_keep_above(True)
win.set_accept_focus(False)

def on_draw(widget, cr):
    dim_alpha = max(0.0, min(0.7, 1.0 - brightness))
    if night:
        cr.set_source_rgba(1.0, 0.55, 0.15, max(0.22, dim_alpha))
    else:
        cr.set_source_rgba(0.0, 0.0, 0.0, dim_alpha)
    cr.set_operator(cairo.OPERATOR_SOURCE)
    cr.paint()
    return False

def on_realize(widget):
    gdk_win = widget.get_window()
    if gdk_win:
        gdk_win.set_override_redirect(True)
        # Click-through empty input region
        gdk_win.input_shape_combine_region(cairo.Region(), 0, 0)

win.connect("draw", on_draw)
win.connect("realize", on_realize)
win.show_all()
Gtk.main()
