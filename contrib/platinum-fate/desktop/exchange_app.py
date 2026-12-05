#!/usr/bin/env python3
"""Package a file or directory as a ZIP and copy it to a Platinum Fate disk."""

import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
import tempfile
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import unicodedata
from zipfile import ZIP_DEFLATED, LargeZipFile, ZipFile


DEFAULT_IMAGE = (Path.home() / "Documents/ChatGPT/Mac OS 9 Emulator"
                 / "platinum_fate/disks/exchange.img")
EXCHANGE = Path(__file__).with_name("exchange.py")
if not EXCHANGE.is_file():
    EXCHANGE = Path(__file__).resolve().parents[1] / "exchange.py"


def suggested_name(path: Path) -> str:
    name = unicodedata.normalize("NFKD", path.stem).encode("ascii", "ignore").decode()
    return (re.sub(r"[^A-Za-z0-9_]", "", name).upper()[:8] or "TRANSFER") + ".ZIP"


def pack(source: Path, archive: Path) -> None:
    def add(item: Path, contents: ZipFile) -> None:
        if item.is_symlink() or not (item.is_file() or item.is_dir()):
            raise ValueError(f"В ZIP можно добавить только обычные файлы и папки. Проверь {item}")
        contents.write(item, item.relative_to(source.parent))

    if not source.name or archive.is_relative_to(source):
        raise ValueError("Выбери папку с файлами, которые нужно перенести.")

    with ZipFile(archive, "x", ZIP_DEFLATED, allowZip64=False,
                 compresslevel=5, strict_timestamps=False) as contents:
        add(source, contents)
        if source.is_dir():
            def fail(error: OSError) -> None:
                raise error

            for directory, folders, files in os.walk(source, onerror=fail):
                for name in sorted(folders + files):
                    add(Path(directory) / name, contents)


def send(source: Path, image: Path, name: str, report=lambda message: None) -> None:
    if not re.fullmatch(r"[A-Z0-9_]{1,8}\.ZIP", name):
        raise ValueError("Имя ZIP должно содержать от 1 до 8 латинских букв, цифр или подчёркиваний.")
    if not image.is_file():
        raise ValueError("Выбери образ EXCHANGE.")
    if source.is_symlink():
        raise ValueError("Выбери исходный файл или папку, на которую указывает ссылка.")
    source = source.resolve(strict=True)
    image = image.resolve(strict=True)
    if source.is_file() and source.samefile(image):
        raise ValueError("Выбери файл для переноса отдельно от образа EXCHANGE.")
    if source.is_dir() and image.is_relative_to(source):
        raise ValueError("Выбери папку, в которой нет подключаемого образа EXCHANGE.")

    with tempfile.TemporaryDirectory(prefix="platinum-exchange-") as directory:
        archive = Path(directory) / name
        report("Создаю ZIP…")
        try:
            pack(source, archive)
        except LargeZipFile as error:
            raise ValueError("ZIP слишком велик для формата без ZIP64. Раздели данные на несколько архивов.") from error
        report("Записываю ZIP на EXCHANGE…")
        result = subprocess.run(
            [sys.executable, EXCHANGE, "put", image, archive],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
        )
        if result.returncode:
            if "exchange disk is in use" in result.stderr:
                raise ValueError("EXCHANGE занят. Выключи Mac OS через меню «Сервис → Выключить».")
            if "already exists on EXCHANGE" in result.stderr:
                raise ValueError(f"{name} уже есть на EXCHANGE. Укажи другое имя архива.")
            raise ValueError(result.stderr.strip() or result.stdout.strip() or "Запись не удалась.")


class ExchangeWindow:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.source = tk.StringVar()
        self.image = tk.StringVar(value=str(DEFAULT_IMAGE))
        self.name = tk.StringVar(value="TRANSFER.ZIP")
        self.status = tk.StringVar(value="Выключи Mac OS перед записью на EXCHANGE.")
        self.messages = Queue()
        self.working = False

        root.title("Platinum Fate Exchange")
        root.minsize(580, 240)
        root.columnconfigure(0, weight=1)
        panel = ttk.Frame(root, padding=18)
        panel.grid(sticky="nsew")
        panel.columnconfigure(0, weight=1)

        ttk.Label(panel, text="Что перенести").grid(row=0, column=0, sticky="w")
        ttk.Entry(panel, textvariable=self.source).grid(row=1, column=0, sticky="ew")
        ttk.Button(panel, text="Файл…", command=self.choose_file).grid(row=1, column=1, padx=(8, 0))
        ttk.Button(panel, text="Папка…", command=self.choose_folder).grid(row=1, column=2, padx=(8, 0))

        ttk.Label(panel, text="Образ EXCHANGE").grid(row=2, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(panel, textvariable=self.image).grid(row=3, column=0, sticky="ew")
        ttk.Button(panel, text="Выбрать…", command=self.choose_image).grid(
            row=3, column=1, columnspan=2, sticky="ew", padx=(8, 0))

        ttk.Label(panel, text="Имя архива").grid(row=4, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(panel, textvariable=self.name, width=17).grid(row=5, column=0, sticky="w")
        self.submit = ttk.Button(panel, text="Упаковать и записать", command=self.start)
        self.submit.grid(row=5, column=1, columnspan=2, sticky="ew", padx=(8, 0))
        ttk.Label(panel, textvariable=self.status, wraplength=530).grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(14, 0))
        root.protocol("WM_DELETE_WINDOW", self.close)

    def set_source(self, path: str) -> None:
        if path:
            self.source.set(path)
            self.name.set(suggested_name(Path(path)))

    def choose_file(self) -> None:
        self.set_source(filedialog.askopenfilename(parent=self.root))

    def choose_folder(self) -> None:
        self.set_source(filedialog.askdirectory(parent=self.root))

    def choose_image(self) -> None:
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("Образы дисков", "*.img")])
        if path:
            self.image.set(path)

    def start(self) -> None:
        if not self.source.get() or not self.image.get():
            messagebox.showwarning("Platinum Fate Exchange", "Укажи файл или папку и образ EXCHANGE.")
            return
        source = Path(self.source.get()).expanduser().absolute()
        image = Path(self.image.get()).expanduser().resolve()
        name = self.name.get().strip().upper()
        self.working = True
        self.submit.state(["disabled"])
        self.status.set("Готовлю файлы…")
        Thread(target=self.write_archive, args=(source, image, name), daemon=True).start()
        self.root.after(100, self.poll)

    def write_archive(self, source: Path, image: Path, name: str) -> None:
        try:
            send(source, image, name, lambda text: self.messages.put(("progress", text)))
        except Exception as error:
            self.messages.put(("error", str(error)))
        else:
            self.messages.put(("done", f"{name} записан. Открой EXCHANGE в Finder."))

    def poll(self) -> None:
        try:
            while True:
                kind, text = self.messages.get_nowait()
                if kind == "progress":
                    self.status.set(text)
                    continue
                self.working = False
                self.submit.state(["!disabled"])
                self.status.set(text if kind == "done" else "Запись не завершена.")
                if kind == "error":
                    messagebox.showerror("Platinum Fate Exchange", text, parent=self.root)
                return
        except Empty:
            self.root.after(100, self.poll)

    def close(self) -> None:
        if not self.working:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    ExchangeWindow(root)
    root.mainloop()
