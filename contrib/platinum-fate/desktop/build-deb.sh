#!/bin/sh
set -eu

desktop_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_dir=$(CDPATH= cd -- "$desktop_dir/../../.." && pwd)
output_dir=${1:-"$repo_dir/build-pf"}
package=platinum-fate-exchange
version=1.3.0
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT

chmod 755 "$stage"
install -d "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/$package" \
    "$stage/usr/share/applications" "$stage/usr/share/doc/$package" \
    "$stage/usr/share/icons/hicolor/256x256/apps" "$output_dir"
install -m 644 "$desktop_dir/exchange_app.py" "$desktop_dir/../exchange.py" \
    "$stage/usr/lib/$package/"
install -m 644 "$desktop_dir/platinum-fate.png" "$stage/usr/lib/$package/platinum-fate.png"
install -m 644 "$desktop_dir/platinum-fate.png" \
    "$stage/usr/share/icons/hicolor/256x256/apps/$package.png"
install -m 644 "$repo_dir/COPYING" "$stage/usr/share/doc/$package/COPYING"
cat > "$stage/usr/share/doc/$package/copyright" <<'EOF'
Platinum Fate Exchange
License: GPL-2.0-or-later. See COPYING in this directory.
The emulator and its firmware have separate license notices in the source tree.
EOF
cat > "$stage/DEBIAN/control" <<EOF
Package: $package
Version: $version
Section: utils
Priority: optional
Architecture: all
Maintainer: Platinum Fate <platinum-fate@localhost>
Depends: python3 (>= 3.9), python3-tk, mtools
Description: Platinum Fate Mac OS 9 launcher and ZIP file transfer
 Starts a local Platinum Fate build and copies classic ZIP archives
 to its EXCHANGE disk while the emulator is shut down.
EOF
cat > "$stage/usr/bin/$package" <<'EOF'
#!/bin/sh
exec python3 /usr/lib/platinum-fate-exchange/exchange_app.py "$@"
EOF
chmod 755 "$stage/usr/bin/$package"
cat > "$stage/usr/share/applications/$package.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Platinum Fate Exchange
Comment=Launch Mac OS 9 and send ZIP archives to EXCHANGE
Comment[ru]=Запуск Mac OS 9 и отправка ZIP-архивов на диск EXCHANGE
Exec=platinum-fate-exchange
Icon=platinum-fate-exchange
StartupWMClass=PlatinumFateExchange
Terminal=false
Categories=Utility;FileTools;
EOF
chmod 644 "$stage/DEBIAN/control" "$stage/usr/share/applications/$package.desktop"
dpkg-deb --root-owner-group --build "$stage" "$output_dir/${package}_${version}_all.deb"
