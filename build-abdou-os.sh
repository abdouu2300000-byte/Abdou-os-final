#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Abdou OS — Final Complete Bootable ISO Builder
# 64-bit | Ultra-Light 1GB RAM | English UI + AR/FR KB | macOS Top + Red/Black Dock
# ==============================================================================

ARCH="${1:-amd64}"
OS_NAME="Abdou-OS"
WORK_DIR="$(pwd)/abdou_build_${ARCH}"
ISO_OUT="$(pwd)/${OS_NAME}-${ARCH}.iso"

if [[ $EUID -ne 0 ]]; then
  echo "Error: Please run as root (sudo ./build-abdou-os.sh amd64)"
  exit 1
fi

echo "[1/6] Installing host build dependencies..."
apt-get update
apt-get install -y debootstrap squashfs-tools xorriso isolinux syslinux-common \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools

echo "[2/6] Bootstrapping minimal Debian Bookworm rootfs ($ARCH)..."
rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR"/{chroot,image/{live,isolinux,boot/grub}}
debootstrap --arch="$ARCH" --variant=minbase bookworm "$WORK_DIR/chroot" http://deb.debian.org/debian/

echo "[3/6] Mounting virtual filesystems..."
mount --bind /dev "$WORK_DIR/chroot/dev"
mount --bind /proc "$WORK_DIR/chroot/proc"
mount --bind /sys "$WORK_DIR/chroot/sys"
cleanup() {
  umount -lf "$WORK_DIR/chroot/dev" || true
  umount -lf "$WORK_DIR/chroot/proc" || true
  umount -lf "$WORK_DIR/chroot/sys" || true
}
trap cleanup EXIT

echo "[4/6] Installing Kernel, Drivers, XFCE, Apps, Fonts, Wine & Waydroid..."
cat << 'CHROOT_EOF' > "$WORK_DIR/chroot/tmp/setup_chroot.sh"
#!/usr/bin/env bash
set -e
export DEBIAN_FRONTEND=noninteractive

apt-get update
if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  apt-get install -y linux-image-amd64
else
  apt-get install -y linux-image-686-pae
fi

apt-get install -y --no-install-recommends \
  live-boot sudo systemd-sysv network-manager firmware-linux-free locales \
  xorg xserver-xorg-video-all pulseaudio pavucontrol alsa-utils xdotool \
  xfce4 xfce4-whiskermenu-plugin xfce4-power-manager xfce4-pulseaudio-plugin xfce4-clipman xautolock plank lightdm \
  chromium thunar xfce4-terminal xfce4-screenshooter file-roller p7zip-full unzip calamares calamares-settings-debian \
  vlc abiword atril mtpaint galculator mousepad  simplescreenrecorder redshift timeshift x11-utils catfish uget ristretto  gparted ncdu lightdm-gtk-greeter fonts-noto-core \
  supertux gnome-chess gnome-mines aisleriot \
  python3 python3-gi python3-psutil gir1.2-gtk-3.0 \
  zram-tools tlp plymouth libnotify-bin neofetch wine curl ca-certificates

# English UI + Arabic & French keyboard (Alt+Shift to switch)
sed -i 's/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen
locale-gen
update-locale LANG=en_US.UTF-8

cat << 'KB_EOF' > /etc/default/keyboard
XKBMODEL="pc105"
XKBLAYOUT="us,ara,fr"
XKBVARIANT=""
XKBOPTIONS="grp:alt_shift_toggle"
KB_EOF

# Max Power & RAM Saving for 1GB RAM PCs
echo -e "ALGO=lz4\nPERCENT=60" > /etc/default/zramswap
echo "abdou-os" > /etc/hostname
sed -i 's/PRETTY_NAME=.*/PRETTY_NAME="Abdou OS 1.0 Lite"/' /etc/os-release || true
echo "vm.swappiness=10" >> /etc/sysctl.conf
systemctl enable tlp || true
for svc in cups bluetooth avahi-daemon; do
  systemctl disable "$svc" 2>/dev/null || true
done

# Lightweight system-wide ad-blocking via /etc/hosts
curl -sL "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts" >> /etc/hosts || true

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  curl -s https://repo.waydro.id | bash || true
  apt-get install -y waydroid || true
  systemctl disable waydroid-container.service || true
fi

useradd -m -s /bin/bash -G sudo abdou || true
echo "abdou:abdou" | chpasswd
mkdir -p /etc/sudoers.d
echo "abdou ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/abdou

mkdir -p /etc/lightdm
cat << 'LDM_EOF' > /etc/lightdm/lightdm.conf
[Seat:*]
autologin-user=abdou
autologin-user-timeout=0
user-session=xfce
LDM_EOF

cat << 'GREET_EOF' > /etc/lightdm/lightdm-gtk-greeter.conf
[greeter]
background=/usr/share/backgrounds/abdou-os.jpg
theme-name=Adwaita-dark
cursor-theme-name=Adwaita
GREET_EOF

apt-get clean
rm -rf /var/lib/apt/lists/*
CHROOT_EOF

chmod +x "$WORK_DIR/chroot/tmp/setup_chroot.sh"
chroot "$WORK_DIR/chroot" /tmp/setup_chroot.sh
rm -f "$WORK_DIR/chroot/tmp/setup_chroot.sh"

echo "[5/6] Configuring Abdou OS UI, Cybromium Start Page, Dock Zoom & Apps..."
mkdir -p "$WORK_DIR/chroot/usr/share/backgrounds" "$WORK_DIR/chroot/usr/share/abdou-os"
cp assets/abdou-wallpaper.jpg "$WORK_DIR/chroot/usr/share/backgrounds/abdou-os.jpg"
cp assets/abdou-chime.wav "$WORK_DIR/chroot/usr/share/abdou-os/chime.wav"
cp apps/abdou-triple-support.py "$WORK_DIR/chroot/usr/local/bin/abdou-triple-support"
cp apps/abdou-optimizer.py "$WORK_DIR/chroot/usr/local/bin/abdou-optimizer"
cp apps/abdou-oobe.py "$WORK_DIR/chroot/usr/local/bin/abdou-oobe"
cp apps/abdou-play.py "$WORK_DIR/chroot/usr/local/bin/abdou-play"
cp apps/abdou-ram-pill.py "$WORK_DIR/chroot/usr/local/bin/abdou-ram-pill"
cp apps/abdou-updater.py "$WORK_DIR/chroot/usr/local/bin/abdou-updater"
cp apps/abdou-screensaver.py "$WORK_DIR/chroot/usr/local/bin/abdou-screensaver"
cp apps/abdou-control-center.py "$WORK_DIR/chroot/usr/local/bin/abdou-control-center"
cp apps/abdou-usb-writer.py "$WORK_DIR/chroot/usr/local/bin/abdou-usb-writer"
chmod +x "$WORK_DIR/chroot/usr/local/bin/"abdou-*

# Custom Cybromium Start Page
cat << 'HTML_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/start.html"
<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Cybromium — Abdou OS</title>
<style>
  body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#09090b;color:#fff;font-family:sans-serif}
  .logo{width:76px;height:76px;border-radius:18px;background:linear-gradient(135deg,#dc2626,#000);border:2px solid #ef4444;display:flex;align-items:center;justify-content:center;font-size:40px;font-weight:900;margin-bottom:14px}
  input{width:340px;padding:12px 18px;border-radius:999px;border:1px solid #dc2626;background:#18181b;color:#fff;font-size:15px;outline:none}
</style></head>
<body>
  <div class="logo">A</div>
  <h2>Cybromium Browser (Ultra-Light RAM Mode)</h2>
  <form action="https://www.google.com/search" method="get">
    <input type="text" name="q" placeholder="Search Google..." autofocus />
  </form>
  <div style="display:flex;gap:10px;margin-top:18px;flex-wrap:wrap;justify-content:center">
    <a href="https://youtube.com" style="padding:8px 16px;border-radius:10px;background:#18181b;border:1px solid #dc2626;color:#fff;text-decoration:none;font-size:13px">YouTube</a>
    <a href="https://mail.google.com" style="padding:8px 16px;border-radius:10px;background:#18181b;border:1px solid #dc2626;color:#fff;text-decoration:none;font-size:13px">Gmail</a>
    <a href="https://facebook.com" style="padding:8px 16px;border-radius:10px;background:#18181b;border:1px solid #dc2626;color:#fff;text-decoration:none;font-size:13px">Facebook</a>
    <a href="https://github.com" style="padding:8px 16px;border-radius:10px;background:#18181b;border:1px solid #dc2626;color:#fff;text-decoration:none;font-size:13px">GitHub</a>
  </div>
</body></html>
HTML_EOF

mkdir -p "$WORK_DIR/chroot/usr/share/applications"
cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-triple.desktop"
[Desktop Entry]
Name=Abdou Triple Support
Exec=abdou-triple-support
Icon=applications-system
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop"
[Desktop Entry]
Name=Abdou RAM Optimizer
Exec=abdou-optimizer
Icon=utilities-system-monitor
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-play.desktop"
[Desktop Entry]
Name=Abdou Play
Exec=abdou-play
Icon=system-software-install
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-updater.desktop"
[Desktop Entry]
Name=Abdou Drivers & Updater
Exec=abdou-updater
Icon=system-software-update
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-netinfo.desktop"
[Desktop Entry]
Name=Abdou Network & IP Info
Exec=xfce4-terminal -e "bash -c 'ip -brief addr; echo ---; nmcli dev status; read -p Press_Enter...'"
Icon=network-wired
Type=Application
Categories=Network;System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-control-center.desktop"
[Desktop Entry]
Name=Abdou Quick Control Center
Exec=abdou-control-center
Icon=preferences-system
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-xkill.desktop"
[Desktop Entry]
Name=Kill Frozen Window (xkill)
Exec=xkill
Icon=process-stop
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-refresh.desktop"
[Desktop Entry]
Name=Abdou Refresh Desktop
Exec=sh -c "xfce4-panel -r && xfwm4 --replace &"
Icon=view-refresh
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-usb-writer.desktop"
[Desktop Entry]
Name=Abdou USB ISO Writer
Exec=abdou-usb-writer
Icon=drive-removable-media
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-disk-usage.desktop"
[Desktop Entry]
Name=Abdou Disk Space Analyzer (ncdu)
Exec=xfce4-terminal -e "ncdu /home/abdou"
Icon=drive-harddisk
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-apk-handler.desktop"
[Desktop Entry]
Name=Install APK with Abdou Waydroid
Exec=sh -c "sudo systemctl start waydroid-container && waydroid app install %f"
MimeType=application/vnd.android.package-archive;
NoDisplay=true
Type=Application
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/cybromium.desktop"
[Desktop Entry]
Name=Cybromium Browser
Exec=chromium --no-first-run --enable-low-end-device-mode --process-per-site --disable-background-networking file:///usr/share/abdou-os/start.html
Icon=web-browser
Type=Application
Categories=Network;WebBrowser;
DESK_EOF

USER_HOME="$WORK_DIR/chroot/home/abdou"
mkdir -p "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml" \
         "$USER_HOME/.config/autostart" \
         "$USER_HOME/.config/plank/dock1" \
         "$USER_HOME/.local/share/plank/themes/AbdouRed" \
         "$USER_HOME/Desktop"

# Plank Dock: Zoom enabled + Dark theme with Red border
cat << 'PLANK_EOF' > "$USER_HOME/.local/share/plank/themes/AbdouRed/dock.theme"
[PlankTheme]
TopRoundness=8
BottomRoundness=0
LineWidth=2
OuterStrokeColor=220;;38;;38;;230
FillStartColor=15;;15;;18;;220
FillEndColor=10;;10;;12;;235
InnerStrokeColor=255;;255;;255;;25
PLANK_EOF

mkdir -p "$USER_HOME/.config/plank/dock1/launchers"
for app in cybromium thunar abdou-play abdou-triple abdou-optimizer abdou-control-center; do
  cat << DOCK_EOF > "$USER_HOME/.config/plank/dock1/launchers/${app}.dockitem"
[PlankDockItemPreferences]
Launcher=file:///usr/share/applications/${app}.desktop
DOCK_EOF
done

cat << 'DCONF_EOF' > "$USER_HOME/.config/plank/dock1/settings"
[net/launchpad/plank/docks/dock1]
theme='AbdouRed'
zoom-enabled=true
zoom-percent=150
icon-size=44
position='bottom'
DCONF_EOF

# Wallpaper
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-desktop" version="1.0">
  <property name="backdrop" type="empty">
    <property name="screen0" type="empty">
      <property name="monitor0" type="empty">
        <property name="workspace0" type="empty">
          <property name="last-image" type="string" value="/usr/share/backgrounds/abdou-os.jpg"/>
          <property name="image-style" type="int" value="5"/>
        </property>
      </property>
      <property name="monitorVirtual1" type="empty">
        <property name="workspace0" type="empty">
          <property name="last-image" type="string" value="/usr/share/backgrounds/abdou-os.jpg"/>
          <property name="image-style" type="int" value="5"/>
        </property>
      </property>
    </property>
  </property>
</channel>
XML_EOF

# Windows-style window buttons on the right (Minimize, Maximize, Close)
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="button_layout" type="string" value="O|HMC"/>
    <property name="use_compositing" type="bool" value="false"/>
  </property>
</channel>
XML_EOF

# Plymouth boot splash with Abdou OS red/black A logo
mkdir -p "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou"
cp assets/abdou-wallpaper.jpg "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou/splash.jpg"
cat << 'PLY_EOF' > "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou/abdou.plymouth"
[Plymouth Theme]
Name=Abdou OS Splash
Description=Red and Black A Logo Boot Splash
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/abdou
ScriptFile=/usr/share/plymouth/themes/abdou/abdou.script
PLY_EOF

cat << 'SCR_EOF' > "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou/abdou.script"
wallpaper_image = Image("splash.jpg");
screen_width = Window.GetWidth();
screen_height = Window.GetHeight();
resized = wallpaper_image.Scale(screen_width, screen_height);
sprite = Sprite(resized);
sprite.SetZ(-100);
SCR_EOF
chroot "$WORK_DIR/chroot" plymouth-set-default-theme abdou || true

# 3-second notification timeout
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-notifyd.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-notifyd" version="1.0">
  <property name="expire-timeout" type="int" value="3"/>
</channel>
XML_EOF

# Dark theme
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0">
  <property name="Net" type="empty">
    <property name="ThemeName" type="string" value="Adwaita-dark"/>
  </property>
</channel>
XML_EOF

# Top macOS-style panel + Side Windows-style Start Menu
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="configver" type="int" value="2"/>
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <value type="int" value="2"/>
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=6;x=0;y=0"/>
      <property name="length" type="uint" value="100"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="size" type="uint" value="28"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="1"/>
        <value type="int" value="2"/>
        <value type="int" value="3"/>
        <value type="int" value="6"/>
        <value type="int" value="7"/>
        <value type="int" value="4"/>
        <value type="int" value="8"/>
      </property>
    </property>
    <property name="panel-2" type="empty">
      <property name="position" type="string" value="p=11;x=1200;y=350"/>
      <property name="mode" type="uint" value="1"/>
      <property name="length" type="uint" value="1"/>
      <property name="size" type="uint" value="44"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="5"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-1" type="string" value="tasklist"/>
    <property name="plugin-2" type="string" value="separator"><property name="expand" type="bool" value="true"/></property>
    <property name="plugin-3" type="string" value="systray"/>
    <property name="plugin-4" type="string" value="clock"><property name="digital-format" type="string" value="%Y-%m-%d  %H:%M"/></property>
    <property name="plugin-5" type="string" value="whiskermenu"/>
    <property name="plugin-6" type="string" value="pulseaudio"/>
    <property name="plugin-7" type="string" value="power-manager-plugin"/>
    <property name="plugin-8" type="string" value="actions"/>
  </property>
</channel>
XML_EOF

cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-keyboard-shortcuts" version="1.0">
  <property name="commands" type="empty">
    <property name="custom" type="empty">
      <property name="&lt;Primary&gt;&lt;Alt&gt;t" type="string" value="xfce4-terminal"/>
      <property name="Print" type="string" value="xfce4-screenshooter"/>
      <property name="Super_L" type="string" value="xfce4-popup-whiskermenu"/>
    </property>
  </property>
</channel>
XML_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-audio-clip.desktop"
[Desktop Entry]
Type=Application
Name=Abdou Audio & Clipboard
Exec=sh -c "xfce4-clipman & sleep 2 && pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ 80% && aplay -q /usr/share/abdou-os/chime.wav"
X-GNOME-Autostart-enabled=true
AUTO_EOF

mkdir -p "$USER_HOME/.config/xfce4/panel"
cat << 'WHISK_EOF' > "$USER_HOME/.config/xfce4/panel/whiskermenu-5.rc"
favorites=cybromium.desktop,abdou-play.desktop,abdou-triple.desktop,abdou-optimizer.desktop,xfce4-terminal.desktop
WHISK_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-screensaver.desktop"
[Desktop Entry]
Type=Application
Name=Abdou Screensaver
Exec=xautolock -time 15 -locker abdou-screensaver
X-GNOME-Autostart-enabled=true
AUTO_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/plank.desktop"
[Desktop Entry]
Type=Application
Name=Plank Dock
Exec=plank
X-GNOME-Autostart-enabled=true
AUTO_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-ram-pill.desktop"
[Desktop Entry]
Type=Application
Name=Abdou RAM Pill
Exec=abdou-ram-pill
X-GNOME-Autostart-enabled=true
AUTO_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-oobe.desktop"
[Desktop Entry]
Type=Application
Name=Abdou OOBE Setup
Exec=sh -c "abdou-oobe && rm -f ~/.config/autostart/abdou-oobe.desktop"
X-GNOME-Autostart-enabled=true
AUTO_EOF

cp "$WORK_DIR/chroot/usr/share/applications/abdou-triple.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-play.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/cybromium.desktop" "$USER_HOME/Desktop/"
cat << 'CAL_EOF' > "$USER_HOME/Desktop/install-abdou-os.desktop"
[Desktop Entry]
Name=Install Abdou OS to Hard Disk
Exec=sudo calamares
Icon=drive-harddisk
Type=Application
Categories=System;
CAL_EOF
chmod +x "$USER_HOME/Desktop/"*.desktop
echo "neofetch" >> "$USER_HOME/.bashrc"
echo 'alias clean="sudo sync && rm -rf /tmp/* ~/.cache/thumbnails/* && echo RAM Cleaned!"' >> "$USER_HOME/.bashrc"
echo "alias update='sudo apt-get update && sudo apt-get upgrade -y'" >> "$USER_HOME/.bashrc"
chroot "$WORK_DIR/chroot" update-desktop-database /usr/share/applications || true
chroot "$WORK_DIR/chroot" chown -R abdou:abdou /home/abdou

echo "[6/6] Building SquashFS and Bootable ISO ($ISO_OUT)..."
cp "$WORK_DIR/chroot"/boot/vmlinuz-* "$WORK_DIR/image/live/vmlinuz"
cp "$WORK_DIR/chroot"/boot/initrd.img-* "$WORK_DIR/image/live/initrd"

umount -lf "$WORK_DIR/chroot/dev" "$WORK_DIR/chroot/proc" "$WORK_DIR/chroot/sys" || true
rm -rf "$WORK_DIR/chroot/tmp/"* "$WORK_DIR/chroot/run/"*
mkdir -p "$WORK_DIR/chroot/"{dev,proc,sys,tmp,run}
mksquashfs "$WORK_DIR/chroot" "$WORK_DIR/image/live/filesystem.squashfs" -comp xz -e boot
cat << 'GRUB_EOF' > "$WORK_DIR/image/boot/grub/grub.cfg"
set timeout=1
set default=0
menuentry "Abdou OS Live (64-bit • Ultra-Light 1GB RAM)" {
    linux /live/vmlinuz boot=live components
    initrd /live/initrd
}
GRUB_EOF

grub-mkrescue -o "$ISO_OUT" "$WORK_DIR/image"
echo "SUCCESS! Bootable ISO created at: $ISO_OUT"
