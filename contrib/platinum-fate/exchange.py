#!/usr/bin/env python3
"""Transfer files through a DOS volume on Platinum Fate's second ATA channel."""

import argparse
import fcntl
from pathlib import Path
import re
import struct
import subprocess


SECTOR_SIZE = 512
PARTITION_START = 1216
LEGACY_SIZE_MIB = 64
EXCHANGE_SIZE_MIB = 5120
FREE_SECTORS = 17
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


def create(path: Path, template: Path, size_mib: int = EXCHANGE_SIZE_MIB) -> None:
    if size_mib not in (LEGACY_SIZE_MIB, EXCHANGE_SIZE_MIB):
        raise ValueError("supported exchange sizes are 64 and 5120 MiB")
    disk_sectors = size_mib * 1024 * 1024 // SECTOR_SIZE
    partition_sectors = disk_sectors - PARTITION_START - FREE_SECTORS
    prefix_size = PARTITION_START * SECTOR_SIZE
    with template.open("rb") as seed:
        prefix = bytearray(seed.read(prefix_size))
    if len(prefix) != prefix_size:
        raise ValueError("truncated Apple partition map or driver partitions")
    check_map(prefix)
    # Preserve the guest-installed ATA drivers and patches before the data volume.
    # Mac OS 9's File Exchange detects the FAT boot sector in this APM entry.
    struct.pack_into(">I", prefix, 4, disk_sectors - 1)
    prefix[VOLUME_ENTRY + 16:VOLUME_ENTRY + 48] = b"Exchange".ljust(32, b"\0")
    for offset in (12, 84):
        struct.pack_into(">I", prefix, VOLUME_ENTRY + offset, partition_sectors)
        struct.pack_into(">I", prefix, FREE_ENTRY + offset, FREE_SECTORS)
    struct.pack_into(">I", prefix, FREE_ENTRY + 8, disk_sectors - FREE_SECTORS)
    with path.open("xb") as disk:
        try:
            fcntl.flock(disk, fcntl.LOCK_EX | fcntl.LOCK_NB)
            disk.truncate(disk_sectors * SECTOR_SIZE)
            disk.write(prefix)
            disk.flush()
            fat32 = ["-F", "-c", "16"] if size_mib == EXCHANGE_SIZE_MIB else []
            subprocess.run(
                ["mformat", "-i", image_address(path), "-T", str(partition_sectors),
                 "-H", str(PARTITION_START), "-v", "EXCHANGE", *fat32, "::"], check=True,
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
        image_bytes = disk.seek(0, 2)
        disk_sectors, remainder = divmod(image_bytes, SECTOR_SIZE)
        if (len(header) != FREE_ENTRY + SECTOR_SIZE or remainder
                or image_bytes not in (LEGACY_SIZE_MIB * 1024**2, EXCHANGE_SIZE_MIB * 1024**2)):
            raise ValueError("use an exchange image created with this tool")
        check_map(header)
        partition_sectors = disk_sectors - PARTITION_START - FREE_SECTORS
        if (struct.unpack_from(">I", header, VOLUME_ENTRY + 12)[0] != partition_sectors
                or struct.unpack_from(">I", header, FREE_ENTRY + 8)[0] != disk_sectors - FREE_SECTORS):
            raise ValueError("use an exchange image created with this tool")

        address = image_address(image)
        if args.command == "list":
            command = ["mdir", "-i", address, "::"]
        elif args.command == "put":
            if re.fullmatch(r"[A-Za-z0-9_]{1,8}\.[A-Za-z0-9_]{1,3}", args.file.name):
                existing = subprocess.run(
                    ["mdir", "-b", "-i", address, f"::{args.file.name}"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                if existing.returncode == 0:
                    raise ValueError(f"{args.file.name} already exists on EXCHANGE")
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
            command.add_argument("--size-mib", choices=(64, 5120), type=int,
                                 default=EXCHANGE_SIZE_MIB)
        if action == "get":
            command.add_argument("name")
        if action in ("put", "get"):
            command.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "create":
            create(args.image, args.template, args.size_mib)
        else:
            transfer(args)
    except BlockingIOError:
        parser.exit(1, "The exchange disk is in use. Shut down the guest before transferring files.\n")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Exchange disk: {error}\n")


if __name__ == "__main__":
    main()
