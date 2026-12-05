#!/bin/sh
set -eu

desktop_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_dir=$(CDPATH= cd -- "$desktop_dir/../../.." && pwd)
output_dir=${1:-"$repo_dir/build-pf"}
package=platinum-fate-exchange
version=1.0.0
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT

chmod 755 "$stage"
install -d "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/$package" \
    "$stage/usr/share/applications" "$output_dir"
install -m 644 "$desktop_dir/exchange_app.py" "$desktop_dir/../exchange.py" \
    "$stage/usr/lib/$package/"
cat > "$stage/DEBIAN/control" <<EOF
Package: $package
Version: $version
Section: utils
Priority: optional
Architecture: all
Maintainer: Platinum Fate <platinum-fate@localhost>
Depends: python3 (>= 3.9), python3-tk, mtools
Description: ZIP file transfer to Platinum Fate Mac OS 9
 Packages files and folders in classic ZIP archives and copies them
 to the EXCHANGE disk while the emulator is shut down.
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
Comment=Send ZIP archives to the Mac OS 9 EXCHANGE disk
Comment[ru]=Отправка ZIP-архивов на диск EXCHANGE в Mac OS 9
Exec=platinum-fate-exchange
Icon=folder
Terminal=false
Categories=Utility;FileTools;
EOF
chmod 644 "$stage/DEBIAN/control" "$stage/usr/share/applications/$package.desktop"
dpkg-deb --root-owner-group --build "$stage" "$output_dir/${package}_${version}_all.deb"
