#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Abdou OS — Final Complete Bootable ISO Builder (Zero XFCE • 100% Custom Shell)
# 64-bit | Ultra-Light 1GB RAM | Openbox + Custom Abdou Phone Bar & Win Taskbar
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

echo "[2/6] Bootstrapping minimal kernel base ($ARCH)..."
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

echo "[4/6] Installing Kernel, Wi-Fi/BT Firmware, Openbox, Apps, Wine32/64 & Waydroid..."
cat << 'CHROOT_EOF' > "$WORK_DIR/chroot/tmp/setup_chroot.sh"
#!/usr/bin/env bash
set -e
export DEBIAN_FRONTEND=noninteractive

cat << 'APT_EOF' > /etc/apt/sources.list
deb http://deb.debian.org/debian bookworm main contrib non-free non-free-firmware
deb http://deb.debian.org/debian-security bookworm-security main contrib non-free non-free-firmware
deb http://deb.debian.org/debian bookworm-updates main contrib non-free non-free-firmware
APT_EOF

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  dpkg --add-architecture i386
fi

apt-get update
if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  apt-get install -y linux-image-amd64
else
  apt-get install -y linux-image-686-pae
fi

apt-get install -y --no-install-recommends \
  live-boot sudo systemd-sysv network-manager network-manager-gnome blueman rfkill wireless-tools \
  firmware-linux-free firmware-iwlwifi firmware-realtek firmware-atheros locales \
  xorg xserver-xorg-video-all xserver-xorg-video-intel arandr brightnessctl \
  pulseaudio pavucontrol alsa-utils xdotool wmctrl gvfs gvfs-backends gvfs-fuse mtp-tools udisks2 ntfs-3g dosfstools \
  openbox obconf feh xcompmgr pcmanfm lxterminal scrot dunst xautolock lightdm lightdm-gtk-greeter \
  chromium file-roller p7zip-full unzip calamares calamares-settings-debian \
  vlc abiword atril mtpaint galculator mousepad simplescreenrecorder guvcview v4l-utils redshift timeshift x11-utils catfish uget ristretto gparted ncdu \
  fonts-noto-core supertux gnome-chess gnome-mines aisleriot \
  python3 python3-gi python3-gi-cairo python3-psutil gir1.2-gtk-3.0 \
  zram-tools tlp plymouth libnotify-bin espeak-ng neofetch weston curl ca-certificates

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  apt-get install -y --no-install-recommends wine wine32 wine64 || apt-get install -y wine || true
else
  apt-get install -y --no-install-recommends wine || true
fi

# Generate English, Arabic, and French locales
sed -i 's/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen
sed -i 's/^# *ar_DZ.UTF-8/ar_DZ.UTF-8/' /etc/locale.gen
sed -i 's/^# *ar_EG.UTF-8/ar_EG.UTF-8/' /etc/locale.gen
sed -i 's/^# *fr_FR.UTF-8/fr_FR.UTF-8/' /etc/locale.gen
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
echo "vm.swappiness=10" >> /etc/sysctl.conf
systemctl enable tlp || true
systemctl enable NetworkManager || true

cat << 'SVC_EOF' > /etc/systemd/system/abdou-autoclean.service
[Unit]
Description=Abdou OS Auto-Clean Temp Caches on Shutdown
DefaultDependencies=no
Before=shutdown.target reboot.target halt.target

[Service]
Type=oneshot
ExecStart=/bin/sh -c "rm -rf /tmp/* /home/abdou/.cache/thumbnails/* /home/abdou/.cache/chromium/Default/Cache/*"

[Install]
WantedBy=halt.target reboot.target shutdown.target
SVC_EOF
systemctl enable abdou-autoclean.service || true

for svc in cups avahi-daemon; do
  systemctl disable "$svc" 2>/dev/null || true
done

# 100% Abdou OS Branding (remove Debian identity strings)
cat << 'OSREL_EOF' > /etc/os-release
PRETTY_NAME="Abdou OS 1.0"
NAME="Abdou OS"
VERSION_ID="1.0"
VERSION="1.0 (Ultra-Light)"
ID=abdouos
HOME_URL="https://github.com/abdouu2300000-byte/Abdou-os-final"
OSREL_EOF
cp /etc/os-release /usr/lib/os-release
echo "Abdou OS 1.0 \n \l" > /etc/issue
echo "Welcome to Abdou OS 1.0!" > /etc/motd
mkdir -p /etc/default
echo 'GRUB_DISTRIBUTOR="Abdou OS"' >> /etc/default/grub

# Lightweight system-wide ad-blocking via /etc/hosts
curl -sL "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts" >> /etc/hosts || true

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  curl -s https://repo.waydro.id | bash || true
  apt-get install -y waydroid || true
  systemctl disable waydroid-container.service || true
fi

useradd -m -s /bin/bash -G sudo,netdev,bluetooth,plugdev abdou || true
echo "abdou:abdou" | chpasswd
mkdir -p /etc/sudoers.d
echo "abdou ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/abdou

mkdir -p /etc/lightdm
cat << 'LDM_EOF' > /etc/lightdm/lightdm.conf
[Seat:*]
autologin-user=abdou
autologin-user-timeout=0
user-session=openbox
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

echo "[5/6] Configuring Custom Abdou OS Shell, Phone Bar, Windows Taskbar & Apps..."
mkdir -p "$WORK_DIR/chroot/usr/share/backgrounds" "$WORK_DIR/chroot/usr/share/abdou-os"
cp assets/abdou-wallpaper.jpg "$WORK_DIR/chroot/usr/share/backgrounds/abdou-os.jpg"
cp assets/abdou-chime.wav "$WORK_DIR/chroot/usr/share/abdou-os/chime.wav"
cp apps/abdou-triple-support.py "$WORK_DIR/chroot/usr/local/bin/abdou-triple-support"
cp apps/abdou-optimizer.py "$WORK_DIR/chroot/usr/local/bin/abdou-optimizer"
cp apps/abdou-oobe.py "$WORK_DIR/chroot/usr/local/bin/abdou-oobe"
cp apps/abdou-play.py "$WORK_DIR/chroot/usr/local/bin/abdou-play"
cp apps/abdou-ram-pill.py "$WORK_DIR/chroot/usr/local/bin/abdou-ram-pill"
cp apps/abdou-taskbar.py "$WORK_DIR/chroot/usr/local/bin/abdou-taskbar"
cp apps/abdou-updater.py "$WORK_DIR/chroot/usr/local/bin/abdou-updater"
cp apps/abdou-screensaver.py "$WORK_DIR/chroot/usr/local/bin/abdou-screensaver"
cp apps/abdou-control-center.py "$WORK_DIR/chroot/usr/local/bin/abdou-control-center"
cp apps/abdou-usb-writer.py "$WORK_DIR/chroot/usr/local/bin/abdou-usb-writer"
cp apps/abdou-ai.py "$WORK_DIR/chroot/usr/local/bin/abdou-ai"
cp apps/abdou-screen-filter.py "$WORK_DIR/chroot/usr/local/bin/abdou-screen-filter"

# Auto-launchers for double-clicking .exe/.msi and .apk files
cat << 'RUN_EOF' > "$WORK_DIR/chroot/usr/local/bin/abdou-run-exe"
#!/usr/bin/env bash
FILE="$1"
notify-send "Abdou OS • Windows Layer" "Launching $(basename "$FILE")..." || true
wineserver -p >/dev/null 2>&1 || true
exec wine "$FILE"
RUN_EOF

cat << 'RUN_EOF' > "$WORK_DIR/chroot/usr/local/bin/abdou-run-apk"
#!/usr/bin/env bash
FILE="$1"
notify-send "Abdou OS • Android Layer" "Preparing $(basename "$FILE")..." || true
if [ ! -f /var/lib/waydroid/waydroid.cfg ]; then
  lxterminal --title="Abdou Android First-Time Setup" -e "bash -c 'echo Initializing Abdou Android Engine...; sudo waydroid init -s VANILLA && sudo systemctl start waydroid-container && waydroid app install \"$FILE\"; read -p Done_Press_Enter...'"
  exit 0
fi
sudo systemctl start waydroid-container
if ! pgrep -x weston >/dev/null; then
  weston --width=1024 --height=680 >/dev/null 2>&1 &
  sleep 2
fi
waydroid app install "$FILE"
WAYLAND_DISPLAY=wayland-1 waydroid show-full-ui >/dev/null 2>&1 &
RUN_EOF

chmod +x "$WORK_DIR/chroot/usr/local/bin/"abdou-*

# Custom Abdou OS ASCII Logo for Terminal (neofetch)
cat << 'LOGO_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/logo.txt"
${c1}           AAA
${c1}          AAAAA
${c1}         AAAAAAA
${c1}        AAA   AAA
${c1}       AAA     AAA
${c1}      AAAAAAAAAAAAA
${c1}     AAAAAAAAAAAAAAA
${c1}    AAA           AAA
${c1}   AAA             AAA
${c7}  Abdou OS 1.0 • Ultra-Light
LOGO_EOF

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
Icon=applications-other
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
Name=Abdou Store
Exec=abdou-play
Icon=system-software-install
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-control-center.desktop"
[Desktop Entry]
Name=Abdou Quick Control Center
Exec=abdou-control-center
Icon=preferences-system
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-ai.desktop"
[Desktop Entry]
Name=Abdou AI Assistant
Exec=abdou-ai
Icon=system-search
Type=Application
Categories=System;Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-camera.desktop"
[Desktop Entry]
Name=Abdou Camera
Exec=guvcview
Icon=camera-web
Type=Application
Categories=AudioVideo;Video;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-disks.desktop"
[Desktop Entry]
Name=My Computer (All Disks)
Exec=pcmanfm computer:///
Icon=drive-harddisk
Type=Application
Categories=System;FileManager;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-apk-handler.desktop"
[Desktop Entry]
Name=Install APK with Abdou Waydroid
Exec=/usr/local/bin/abdou-run-apk %f
MimeType=application/vnd.android.package-archive;
NoDisplay=true
Type=Application
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-wine-handler.desktop"
[Desktop Entry]
Name=Run Windows App with Abdou Wine
Exec=/usr/local/bin/abdou-run-exe %f
MimeType=application/x-ms-dos-executable;application/vnd.microsoft.portable-executable;application/x-msi;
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
mkdir -p "$USER_HOME/.config/openbox" "$USER_HOME/.config/gtk-3.0" "$USER_HOME/Desktop"

# Dark GTK3 Theme
cat << 'GTK_EOF' > "$USER_HOME/.config/gtk-3.0/settings.ini"
[Settings]
gtk-theme-name=Adwaita-dark
gtk-application-prefer-dark-theme=1
GTK_EOF

# Openbox Window Manager Config (Windows-style right buttons, dark theme, shortcuts)
cat << 'OB_EOF' > "$USER_HOME/.config/openbox/rc.xml"
<?xml version="1.0" encoding="UTF-8"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <theme>
    <name>Nightmare</name>
    <titleLayout>NLIMC</titleLayout>
  </theme>
  <margins>
    <top>38</top>
    <bottom>46</bottom>
    <left>0</left>
    <right>0</right>
  </margins>
  <keyboard>
    <keybind key="C-A-t"><action name="Execute"><command>lxterminal</command></action></keybind>
    <keybind key="Print"><action name="Execute"><command>scrot /home/abdou/Desktop/screenshot.png</command></action></keybind>
  </keyboard>
</openbox_config>
OB_EOF

# Openbox Autostart: Wallpaper, Desktop, Keyboard Light, Wi-Fi/BT, Custom Top Phone Bar, Custom Bottom Taskbar
cat << 'AUTO_EOF' > "$USER_HOME/.config/openbox/autostart"
setxkbmap -layout us,ara,fr -option grp:alt_shift_toggle &
xset led 3 &
xcompmgr -n &
feh --bg-scale /usr/share/backgrounds/abdou-os.jpg &
pcmanfm --desktop &
dunst &
nm-applet &
blueman-applet &
abdou-ram-pill &
abdou-taskbar &
xautolock -time 15 -locker abdou-screensaver &
(sleep 2 && pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ 80% && aplay -q /usr/share/abdou-os/chime.wav) &
if [ ! -f ~/.abdou_oobe_done ]; then
  (abdou-oobe && touch ~/.abdou_oobe_done) &
fi
AUTO_EOF
chmod +x "$USER_HOME/.config/openbox/autostart"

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
mkdir -p "$WORK_DIR/chroot/etc/initramfs-tools/conf.d"
echo "FRAMEBUFFER=y" > "$WORK_DIR/chroot/etc/initramfs-tools/conf.d/splash"
chroot "$WORK_DIR/chroot" plymouth-set-default-theme -R abdou || true

cp "$WORK_DIR/chroot/usr/share/applications/abdou-ai.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-camera.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-disks.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-triple.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-play.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-control-center.desktop" "$USER_HOME/Desktop/"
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

cat << 'BASH_EOF' >> "$USER_HOME/.bashrc"
alias neofetch='neofetch --ascii /usr/share/abdou-os/logo.txt --ascii_colors 1 7 --disable packages'
neofetch
alias clean='sudo sh -c "sync; echo 3 > /proc/sys/vm/drop_caches" && rm -rf /tmp/* ~/.cache/thumbnails/* && echo RAM Cleaned!'
alias update='sudo apt-get update && sudo apt-get upgrade -y'
BASH_EOF

cat << 'MIME_EOF' > "$USER_HOME/.config/mimeapps.list"
[Default Applications]
application/vnd.android.package-archive=abdou-apk-handler.desktop
application/x-ms-dos-executable=abdou-wine-handler.desktop
application/vnd.microsoft.portable-executable=abdou-wine-handler.desktop
application/x-msi=abdou-wine-handler.desktop
MIME_EOF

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
menuentry "Abdou OS 1.0 (64-bit • Ultra-Light 1GB RAM)" {
    linux /live/vmlinuz boot=live persistence components quiet splash
    initrd /live/initrd
}
GRUB_EOF

grub-mkrescue -o "$ISO_OUT" "$WORK_DIR/image"
echo "SUCCESS! Bootable ISO created at: $ISO_OUT"
