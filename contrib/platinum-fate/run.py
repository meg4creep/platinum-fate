#!/usr/bin/env python3
"""Boot Mac OS 9 with the locally built Platinum Fate emulator."""

import argparse
from contextlib import ExitStack
import fcntl
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT.parent / "platinum_fate"


def ide_drive(path, index, cd=False):
    # QEMU's legacy key/value options escape commas by doubling them.
    filename = str(path.resolve()).replace(",", ",,")
    options = f"file={filename},format=raw,if=ide,index={index}"
    if cd:
        options += ",media=cdrom,readonly=on"
    return ["-drive", options]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emulator", type=Path, default=ROOT / "build-pf/qemu-system-ppc",
                        help="override the emulator executable")
    parser.add_argument("--qemu", dest="emulator", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--disk", type=Path, help="raw system disk (default: migrated 20 GiB disk)")
    parser.add_argument("--cdrom", type=Path, help="boot from a read-only ISO")
    parser.add_argument("--share-disk", type=Path, help="raw EXCHANGE disk")
    parser.add_argument("--ram-mib", type=int, default=128)
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--rom", type=Path, help="override the bundled Screamer OpenBIOS")
    parser.add_argument("--via", choices=["cuda", "pmu", "pmu-adb"],
                        help="override the default PMU and USB input profile")
    parser.add_argument("--display", choices=["sdl", "none"], default="sdl")
    parser.add_argument("--audio", default="sdl", help="audio driver and options")
    parser.add_argument("--network", choices=["none", "user"], default="none",
                        help="enable Mac99 Ethernet with IPv4 DHCP and NAT (default: none)")
    parser.add_argument("--chime", type=Path, default=LEGACY / "media/startup-chime.wav")
    parser.add_argument("--no-chime", action="store_true")
    parser.add_argument("--qmp", help="monitor connection, e.g. stdio")
    args = parser.parse_args()
    if args.ram_mib < 1:
        parser.error("--ram-mib must be positive")
    if args.cdrom and args.share_disk:
        parser.error("boot from the installed system to use EXCHANGE")
    match = re.fullmatch(r"([1-9][0-9]{0,4})x([1-9][0-9]{0,4})", args.resolution)
    if not match or any(int(dimension) > 65535 for dimension in match.groups()):
        parser.error("--resolution must be WIDTHxHEIGHT (each at most 65535)")
    if args.disk is None and args.cdrom is None:
        args.disk = LEGACY / "disks/macos91-20g.img"
    return args


def lock_media(files, path, identities, writable):
    media = files.enter_context(path.open("r+b" if writable else "rb"))
    info = os.fstat(media.fileno())
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"{path} must be a regular image file")
    identity = (info.st_dev, info.st_ino)
    if identity in identities:
        raise ValueError(f"{path} is already attached to this machine")
    identities.add(identity)
    if writable:
        # exchange.py uses flock too. Inherit the descriptor across exec so
        # the host utility waits for guest shutdown before writing the volume.
        fcntl.flock(media, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.set_inheritable(media.fileno(), True)


def main():
    args = parse_args()
    qemu = args.emulator.resolve()
    if not qemu.is_file() or not os.access(qemu, os.X_OK):
        sys.exit("Platinum Fate: исполняемый файл эмулятора не найден. Собери эмулятор по README.")

    machine = "platinum-fate" + (f",via={args.via}" if args.via else "")
    nic = "user,model=sungem,id=pfnet,ipv6=off" if args.network == "user" else "none"
    command = [str(qemu), "-L", str(ROOT / "pc-bios"), "-machine", machine,
               "-accel", "tcg", "-m", str(args.ram_mib), "-g", args.resolution + "x32",
               "-vga", "std", "-global", "VGA.edid=off",
               "-name", "Platinum Fate", "-display", args.display, "-audio", args.audio,
               "-monitor", "none", "-serial", "none", "-parallel", "none", "-nic", nic,
               "-boot", "d" if args.cdrom else "c"]
    if args.qmp:
        command += ["-qmp", args.qmp]

    try:
        if args.rom:
            command += ["-bios", str(args.rom.resolve(strict=True))]
        with ExitStack() as media:
            identities = set()
            for index, path, cd in ((0, args.disk, False), (2, args.cdrom, True),
                                    (2, args.share_disk, False)):
                if path:
                    lock_media(media, path, identities, writable=not cd)
                    command += ide_drive(path, index, cd)
            player = shutil.which("aplay")
            if (player and not args.no_chime and args.display != "none"
                    and args.audio.split(",", 1)[0] != "none" and args.chime.is_file()):
                subprocess.Popen([player, "-q", args.chime], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.environ.setdefault("PLATINUM_FATE_HOTKEYS", "1")
            os.environ.setdefault("PLATINUM_FATE_ICON",
                                  str(Path(__file__).parent / "desktop/platinum-fate.bmp"))
            os.environ["SDL_VIDEO_X11_WMCLASS"] = "PlatinumFate"
            os.environ["SDL_VIDEO_WAYLAND_WMCLASS"] = "PlatinumFate"
            os.execv(qemu, command)
    except BlockingIOError:
        sys.exit("A disk image is in use. Shut down the other guest or transfer first.")
    except (OSError, ValueError) as error:
        sys.exit(f"Platinum Fate: {error}")


if __name__ == "__main__":
    main()
