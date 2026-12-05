#!/usr/bin/env python3
"""Transfer files through a DOS volume on Platinum Fate's second ATA channel."""

import argparse
import fcntl
from pathlib import Path
import struct
import subprocess


SECTOR_SIZE = 512
PARTITION_START = 1216
DISK_SECTORS = 131072
FREE_SECTORS = 17
PARTITION_SECTORS = DISK_SECTORS - PARTITION_START - FREE_SECTORS
VOLUME_ENTRY = 6 * SECTOR_SIZE
FREE_ENTRY = 7 * SECTOR_SIZE
DEFAULT_TEMPLATE = (Path(__file__).resolve().parents[3] / "platinum_fate" / "media"
                    / "exchange-apm-template.bin")


def image_address(path: Path) -> str:
    return f"{path.resolve()}@@{PARTITION_START * SECTOR_SIZE}"


def check_map(header: bytes) -> None:
    if (header[:4] != b"ER\x02\x00"
            or struct.unpack_from(">H", header, 16)[0] != 2
            or header[VOLUME_ENTRY:VOLUME_ENTRY + 2] != b"PM"
            or struct.unpack_from(">II", header, VOLUME_ENTRY + 4) != (7, PARTITION_START)
            or header[VOLUME_ENTRY + 48:VOLUME_ENTRY + 58] != b"Apple_HFS\0"
            or header[FREE_ENTRY:FREE_ENTRY + 2] != b"PM"
            or header[FREE_ENTRY + 48:FREE_ENTRY + 59] != b"Apple_Free\0"):
        raise ValueError("the image needs the seven-entry Apple partition map made by Mac OS 9")


def create(path: Path, template: Path) -> None:
    prefix_size = PARTITION_START * SECTOR_SIZE
    with template.open("rb") as seed:
        prefix = bytearray(seed.read(prefix_size))
    if len(prefix) != prefix_size:
        raise ValueError("truncated Apple partition map or driver partitions")
    check_map(prefix)
    # Preserve the guest-installed ATA drivers and patches before the data volume.
    # Mac OS 9 recognizes the FAT boot sector inside this Apple_HFS entry.
    struct.pack_into(">I", prefix, 4, DISK_SECTORS - 1)
    prefix[VOLUME_ENTRY + 16:VOLUME_ENTRY + 48] = b"Exchange".ljust(32, b"\0")
    for offset in (12, 84):
        struct.pack_into(">I", prefix, VOLUME_ENTRY + offset, PARTITION_SECTORS)
        struct.pack_into(">I", prefix, FREE_ENTRY + offset, FREE_SECTORS)
    struct.pack_into(">I", prefix, FREE_ENTRY + 8, DISK_SECTORS - FREE_SECTORS)
    with path.open("xb") as disk:
        try:
            fcntl.flock(disk, fcntl.LOCK_EX | fcntl.LOCK_NB)
            disk.truncate(DISK_SECTORS * SECTOR_SIZE)
            disk.write(prefix)
            disk.flush()
            subprocess.run(
                ["mformat", "-i", image_address(path), "-T", str(PARTITION_SECTORS),
                 "-H", str(PARTITION_START), "-v", "EXCHANGE", "::"],
                check=True,
            )
        except (OSError, subprocess.SubprocessError):
            path.unlink()
            raise


def transfer(args: argparse.Namespace) -> None:
    image = args.image
    with image.open("rb") as disk:
        fcntl.flock(disk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.command in ("put", "get") and args.file.exists() and args.file.samefile(image):
            raise ValueError("the transfer path must be separate from the exchange image")
        header = disk.read(FREE_ENTRY + SECTOR_SIZE)
        if (len(header) != FREE_ENTRY + SECTOR_SIZE
                or disk.seek(0, 2) != DISK_SECTORS * SECTOR_SIZE):
            raise ValueError("use an exchange image created with this tool")
        check_map(header)
        if struct.unpack_from(">I", header, VOLUME_ENTRY + 12)[0] != PARTITION_SECTORS:
            raise ValueError("use an exchange image created with this tool")

        address = image_address(image)
        if args.command == "list":
            command = ["mdir", "-i", address, "::"]
        elif args.command == "put":
            command = ["mcopy", "-i", address, str(args.file.resolve()), "::"]
        else:
            command = ["mcopy", "-i", address, f"::{args.name}", str(args.file.resolve())]
        subprocess.run(command, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    for action in ("create", "list", "put", "get"):
        command = actions.add_parser(action)
        command.add_argument("image", type=Path)
        if action == "create":
            command.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
        if action == "get":
            command.add_argument("name")
        if action in ("put", "get"):
            command.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "create":
            create(args.image, args.template)
        else:
            transfer(args)
    except BlockingIOError:
        parser.exit(1, "The exchange disk is in use. Shut down the guest before transferring files.\n")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Exchange disk: {error}\n")


if __name__ == "__main__":
    main()
