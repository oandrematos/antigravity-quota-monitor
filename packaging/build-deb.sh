#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP_ID="antigravity-quota-monitor"
VERSION="$(python3 -c "import sys; sys.path.insert(0, '$ROOT/src'); from ag_quota import constants; print(constants.APP_VERSION)")"
ARCH=all
GPU_DEPS=""
if [[ ${1:-} == --with-gpu ]]; then
    ARCH=amd64
    GPU_DEPS=", libgtk-3-0, libstdc++6, libgl1, libegl1"
    GPU="$ROOT/flutter_app/build/linux/x64/release/bundle"
    test -x "$GPU/ag_quota_monitor"
    grep -Fq "version: $VERSION+" "$ROOT/flutter_app/pubspec.yaml"
elif (( $# )); then
    echo "Uso: $0 [--with-gpu]" >&2
    exit 2
fi
PKG_DIR="$ROOT/build/deb/${APP_ID}_${VERSION}_${ARCH}"
OUT_DEB="$ROOT/dist/${APP_ID}_${VERSION}_${ARCH}.deb"

rm -rf "$ROOT/build/deb"
mkdir -p "$ROOT/dist"
mkdir -p "$PKG_DIR/DEBIAN"
mkdir -p "$PKG_DIR/opt/$APP_ID/src"
mkdir -p "$PKG_DIR/opt/$APP_ID/bin"
mkdir -p "$PKG_DIR/opt/$APP_ID/assets"
mkdir -p "$PKG_DIR/usr/bin"
mkdir -p "$PKG_DIR/usr/share/applications"
mkdir -p "$PKG_DIR/usr/share/icons/hicolor/scalable/apps"
mkdir -p "$PKG_DIR/etc/xdg/autostart"

# Copia código e assets limpos (sem pycache, sem dados locais).
cp -r "$ROOT/src/ag_quota" "$PKG_DIR/opt/$APP_ID/src/"
find "$PKG_DIR/opt/$APP_ID" -name '__pycache__' -type d -exec rm -rf {} +
cp "$ROOT/bin/$APP_ID" "$PKG_DIR/opt/$APP_ID/bin/$APP_ID"
chmod 755 "$PKG_DIR/opt/$APP_ID/bin/$APP_ID"
cp "$ROOT/assets/$APP_ID.svg" "$PKG_DIR/opt/$APP_ID/assets/"
cp "$ROOT/assets/gauges_catalog.json" "$PKG_DIR/opt/$APP_ID/assets/"
cp "$ROOT/themes_v2.json" "$PKG_DIR/opt/$APP_ID/"
cp "$ROOT/assets/$APP_ID.svg" "$PKG_DIR/usr/share/icons/hicolor/scalable/apps/$APP_ID.svg"

# Gera PNGs em múltiplos tamanhos usando Cairo/GdkPixbuf/rsvg (sem deps extras).
python3 - "$ROOT/assets/$APP_ID.svg" "$PKG_DIR/usr/share/icons/hicolor" "$APP_ID" <<'PY'
import sys
from pathlib import Path
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

svg_path, base_dir, app_id = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
for sz in (16, 24, 32, 48, 64, 128, 256):
    out_dir = base_dir / f"{sz}x{sz}" / "apps"
    out_dir.mkdir(parents=True, exist_ok=True)
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(svg_path, sz, sz, True)
    pb.savev(str(out_dir / f"{app_id}.png"), "png", [], [])
PY

# Symlink no PATH do sistema.
ln -s "/opt/$APP_ID/bin/$APP_ID" "$PKG_DIR/usr/bin/$APP_ID"

# Atalho no menu de aplicativos (abre janela normal redimensionável).
cat > "$PKG_DIR/usr/share/applications/$APP_ID.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Antigravity Quota Monitor
Comment=Monitor de cotas do Antigravity (somente leitura) na bandeja do sistema
Exec=/usr/bin/$APP_ID --window
Icon=$APP_ID
Terminal=false
Categories=Utility;Development;
StartupNotify=false
Keywords=antigravity;quota;cota;gemini;claude;tray;
EOF

if [[ $ARCH == amd64 ]]; then
    cp -a "$GPU" "$PKG_DIR/opt/$APP_ID/gpu"
    ln -s "/opt/$APP_ID/gpu/ag_quota_monitor" "$PKG_DIR/usr/bin/antigravity-quota-gpu"
    desktop="$PKG_DIR/usr/share/applications/$APP_ID.desktop"
    sed -i "s|^Exec=.*|Exec=/usr/bin/antigravity-quota-gpu|" "$desktop"
    cat >> "$desktop" <<EOF
Actions=Manager;

[Desktop Action Manager]
Name=Contas e atualizações (GTK)
Exec=/usr/bin/$APP_ID --window
EOF
fi

# Autostart global padrão (o usuário pode desativar pelo app via ~/.config/autostart).
cat > "$PKG_DIR/etc/xdg/autostart/$APP_ID.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Antigravity Quota Monitor
Comment=Monitor de cotas do Antigravity (somente leitura) na bandeja do sistema
Exec=/usr/bin/$APP_ID --minimized
Icon=$APP_ID
Terminal=false
Categories=Utility;Development;
StartupNotify=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=3
EOF

# Metadados DEBIAN.
cat > "$PKG_DIR/DEBIAN/control" <<EOF
Package: $APP_ID
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Depends: python3 (>= 3.10), python3-gi, python3-cairo, python3-cryptography, gir1.2-gtk-3.0, gir1.2-ayatanaappindicator3-0.1, libsecret-tools$GPU_DEPS
Maintainer: Skuld (Frota Nexus) <noreply@local>
Description: Monitor de cotas Antigravity na bandeja do sistema (Linux)
 Exibe cotas somente leitura de 20+ contas Google do Antigravity
 (janelas 5h e semanal para Gemini e Claude/GPT), com login OAuth local
 em modo 600, exportacao atomica quotas.json e autostart.
EOF

cat > "$PKG_DIR/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
exit 0
EOF
chmod 755 "$PKG_DIR/DEBIAN/postinst"

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DEB"
ls -lh "$OUT_DEB"
