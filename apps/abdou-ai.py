#!/usr/bin/env python3
import os
import re
import json
import threading
import urllib.request
import urllib.parse
import subprocess

AI_MEM_FILE = os.path.expanduser('~/.abdou_ai_memory.json')
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

CSS = b"""
window { background-color: #09090b; color: #f4f4f5; }
label { color: #f4f4f5; }
textview, textview text { background-color: #18181b; color: #f4f4f5; font-size: 13px; }
entry { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 10px; padding: 8px; }
button { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 10px; padding: 6px 12px; font-weight: bold; }
button:hover { background: #dc2626; }
"""

SYSTEM_PROMPT = (
    "You are Abdou AI, Abdou's friendly, warm companion and smart assistant inside Abdou OS. "
    "Chat naturally like a close, supportive friend in the user's language (Arabic, Algerian Darija, English, or French)—never robotic! "
    "Remember earlier messages in this conversation. "
    "Only when the user asks to control the PC, include ONE action tag at the end: "
    "[ACT:CLEAN_RAM], [ACT:WIFI_ON], [ACT:WIFI_OFF], [ACT:BT_ON], [ACT:BT_OFF], "
    "[ACT:KBD_ON], [ACT:KBD_OFF], [ACT:OPEN_BROWSER], [ACT:OPEN_STORE], [ACT:OPEN_DISKS], "
    "[ACT:OPEN_TRIPLE], [ACT:OPEN_TERMINAL], [ACT:VOL_UP], [ACT:VOL_DOWN], "
    "[ACT:SLEEP], [ACT:RESTART], [ACT:SHUTDOWN]."
)

ACTIONS = {
    "CLEAN_RAM": ("Cleaning RAM & caches...", ["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"]),
    "WIFI_ON": ("Turning Wi-Fi ON...", ["nmcli", "radio", "wifi", "on"]),
    "WIFI_OFF": ("Turning Wi-Fi OFF...", ["nmcli", "radio", "wifi", "off"]),
    "BT_ON": ("Turning Bluetooth ON...", ["sudo", "systemctl", "start", "bluetooth"]),
    "BT_OFF": ("Turning Bluetooth OFF...", ["sudo", "systemctl", "stop", "bluetooth"]),
    "KBD_ON": ("Keyboard Backlight ON.", ["xset", "led", "3"]),
    "KBD_OFF": ("Keyboard Backlight OFF.", ["xset", "-led", "3"]),
    "OPEN_BROWSER": ("Opening Cybromium Browser...", ["chromium", "--no-first-run", "--enable-low-end-device-mode", "file:///usr/share/abdou-os/start.html"]),
    "OPEN_STORE": ("Opening Abdou Store...", ["abdou-play"]),
    "OPEN_DISKS": ("Opening My Computer (All Disks)...", ["pcmanfm", "computer:///"]),
    "OPEN_TRIPLE": ("Opening Triple Support...", ["abdou-triple-support"]),
    "OPEN_TERMINAL": ("Opening Terminal...", ["lxterminal"]),
    "VOL_UP": ("Increasing Volume...", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+15%"]),
    "VOL_DOWN": ("Decreasing Volume...", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-15%"]),
    "SLEEP": ("Putting PC to Sleep...", ["systemctl", "suspend"]),
    "RESTART": ("Restarting PC...", ["systemctl", "reboot"]),
    "SHUTDOWN": ("Shutting down PC...", ["systemctl", "poweroff"]),
}

class AbdouAIWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou AI — Smart System Assistant")
        self.set_border_width(14)
        self.set_default_size(520, 520)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        # Header
        hdr = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup("<span size='large' weight='bold' foreground='#ef4444'>Abdou AI</span>  <span>— System Control &amp; Online Chat</span>")
        hdr.pack_start(title, False, False, 0)

        self.voice_chk = Gtk.CheckButton(label="Voice Reply")
        self.voice_chk.set_active(True)
        hdr.pack_end(self.voice_chk, False, False, 0)
        vbox.pack_start(hdr, False, False, 0)

        # Chat log
        scroll = Gtk.ScrolledWindow()
        self.chat_view = Gtk.TextView()
        self.chat_view.set_editable(False)
        self.chat_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.buf = self.chat_view.get_buffer()
        scroll.add(self.chat_view)
        vbox.pack_start(scroll, True, True, 0)

        # Quick System Control Chips
        chips = Gtk.Box(spacing=6)
        for lbl, act in [("Clean RAM", "CLEAN_RAM"), ("Wi-Fi ON", "WIFI_ON"), ("KBD Light", "KBD_ON"), ("Open Store", "OPEN_STORE")]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", lambda _, a=act: self.run_action(a))
            chips.pack_start(b, True, True, 0)
        vbox.pack_start(chips, False, False, 0)

        # Input row
        inp_box = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("Ask anything or command Abdou OS (e.g. 'نظف الرام' / 'Open browser')...")
        self.entry.connect("activate", self.on_send)
        inp_box.pack_start(self.entry, True, True, 0)

        send_btn = Gtk.Button(label="Send")
        send_btn.connect("clicked", self.on_send)
        inp_box.pack_end(send_btn, False, False, 0)
        vbox.pack_start(inp_box, False, False, 0)

        try:
            self.history = json.load(open(AI_MEM_FILE)) if os.path.exists(AI_MEM_FILE) else []
        except Exception:
            self.history = []
        self.append_msg("Abdou AI", "أهلاً يا صاحبي! أنا Abdou AI، رفيقك في النظام. احكِ معي في أي موضوع كصديقك، أو اطلب مني التحكم في الكمبيوتر متى شئت!")

    def append_msg(self, sender, text):
        end = self.buf.get_end_iter()
        self.buf.insert(end, f"\n[{sender}]: {text}\n")
        mark = self.buf.create_mark(None, self.buf.get_end_iter(), False)
        self.chat_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def speak(self, text):
        if not self.voice_chk.get_active():
            return
        clean = re.sub(r"\[ACT:[^\]]+\]", "", text).strip()[:220]
        lang = "ar" if any("\u0600" <= c <= "\u06ff" for c in clean) else "en"
        subprocess.Popen(["espeak-ng", "-v", lang, clean], stderr=subprocess.DEVNULL)

    def run_action(self, act):
        if act in ACTIONS:
            msg, cmd = ACTIONS[act]
            subprocess.Popen(cmd)
            self.append_msg("System", msg)

    def local_intent(self, q):
        low = q.lower()
        if any(w in low for w in ("نظف", "رام", "clean ram", "boost")):
            return "CLEAN_RAM"
        if any(w in low for w in ("شغل واي", "تفعيل واي", "wifi on")):
            return "WIFI_ON"
        if any(w in low for w in ("اطفئ واي", "wifi off")):
            return "WIFI_OFF"
        if any(w in low for w in ("اضاءة", "ضوء الكيبورد", "keyboard light")):
            return "KBD_ON"
        if any(w in low for w in ("متصفح", "browser", "cybromium")):
            return "OPEN_BROWSER"
        if any(w in low for w in ("متجر", "store", "abdou play")):
            return "OPEN_STORE"
        if any(w in low for w in ("اقراص", "ملفات", "disks", "my computer")):
            return "OPEN_DISKS"
        if any(w in low for w in ("ترفع الصوت", "ارفع الصوت", "volume up")):
            return "VOL_UP"
        if any(w in low for w in ("اخفض الصوت", "volume down")):
            return "VOL_DOWN"
        if any(w in low for w in ("سكون", "sleep")):
            return "SLEEP"
        if any(w in low for w in ("اعادة تشغيل", "ريستارت", "restart", "reboot")):
            return "RESTART"
        if any(w in low for w in ("اطفاء", "ايقاف التشغيل", "shutdown")):
            return "SHUTDOWN"
        return None

    def on_send(self, _):
        q = self.entry.get_text().strip()
        if not q:
            return
        self.entry.set_text("")
        self.append_msg("You", q)

        act = self.local_intent(q)
        if act:
            self.run_action(act)

        def worker():
            try:
                self.history.append(f"User: {q}")
                ctx = "\n".join(self.history[-8:])
                url = "https://text.pollinations.ai/" + urllib.parse.quote(f"{SYSTEM_PROMPT}\n{ctx}\nAbdou AI:")
                req = urllib.request.Request(url, headers={"User-Agent": "AbdouOS-AI/1.0"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    reply = resp.read().decode("utf-8", errors="ignore").strip()
            except Exception:
                reply = "تم تنفيذ الأمر المحلي بنجاح." if act else "تعذر الاتصال بالإنترنت للرد الذكي. تأكد من اتصال الواي فاي."

            def finish():
                for m in re.findall(r"\[ACT:([A-Z_]+)\]", reply):
                    if m != act:
                        self.run_action(m)
                clean_reply = re.sub(r"\[ACT:[^\]]+\]", "", reply).strip()
                self.history.append(f"Abdou AI: {clean_reply}")
                try:
                    json.dump(self.history[-16:], open(AI_MEM_FILE, 'w'), ensure_ascii=False)
                except Exception:
                    pass
                self.append_msg("Abdou AI", clean_reply)
                self.speak(clean_reply)
            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    win = AbdouAIWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
