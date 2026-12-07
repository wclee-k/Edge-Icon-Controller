"""Convert deliberately dropped URLs/files to entries without moving or launching them."""

from __future__ import annotations

import configparser
from pathlib import Path

from PySide6.QtCore import QMimeData

from .model import Entry, normalize_website, validate_entry

BRANDS = {
    "chatgpt.com": ("ChatGPT", "openai", "#10a78d"),
    "www.youtube.com": ("YouTube", "youtube", "#ff183d"),
    "youtube.com": ("YouTube", "youtube", "#ff183d"),
    "music.youtube.com": ("YT Music", "youtubemusic", "#ff183d"),
    "mail.google.com": ("Gmail", "gmail", "#ffffff"),
}


def website_entry(address: str, name: str = "") -> Entry:
    from urllib.parse import urlsplit
    address = normalize_website(address)
    host = urlsplit(address).hostname or "웹사이트"
    label, icon, color = BRANDS.get(host.lower(), (host.removeprefix("www."), "auto", "#3b82f6"))
    if host == "naver.com" or host.endswith(".naver.com"):
        label, color = "NAVER", "#03c75a"
    return Entry(name or label, address, "website", icon, color)


def path_entry(path: Path) -> Entry:
    if path.suffix.lower() == ".url":
        if path.stat().st_size > 65_536:
            raise ValueError("웹사이트 바로가기 파일이 너무 큽니다.")
        raw = path.read_bytes()
        text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        parser = configparser.ConfigParser(interpolation=None)
        parser.read_string(text)
        try:
            address = parser.get("InternetShortcut", "URL")
        except configparser.Error as error:
            raise ValueError("웹사이트 바로가기의 주소를 읽을 수 없습니다.") from error
        return website_entry(address, path.stem)
    kind = "folder" if path.is_dir() else "application" if path.suffix.lower() in {".exe", ".lnk"} else "file"
    return validate_entry(Entry(path.stem or path.name, str(path.resolve()), kind, "native", "#738da7"))


def entries_from_mime(mime: QMimeData) -> tuple[list[Entry], list[str]]:
    entries, errors = [], []
    if mime.hasUrls():
        for url in mime.urls()[:100]:
            try:
                entries.append(path_entry(Path(url.toLocalFile())) if url.isLocalFile() else website_entry(url.toString()))
            except (OSError, ValueError, UnicodeError, configparser.Error) as error:
                errors.append(str(error))
    elif mime.hasText():
        try:
            entries.append(website_entry(mime.text().strip()))
        except ValueError as error:
            errors.append(str(error))
    return entries, errors
