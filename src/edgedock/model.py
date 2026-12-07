"""Local settings and launcher validation; no network or shell execution."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

MAX_ENTRIES = 100
MAX_CONFIG_BYTES = 1_048_576
KINDS = {"website", "application", "folder", "file", "builtin", "installed"}
PROFILE_FIELDS = {"entries", "side", "auto_hide", "pinned", "opacity", "dial_opacity", "y_ratio", "mode", "open_mode"}


@dataclass
class Entry:
    name: str
    target: str
    kind: str = "website"
    icon: str = "link"
    color: str = "#3b82f6"
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @classmethod
    def from_dict(cls, data: dict) -> "Entry":
        if not isinstance(data, dict):
            raise ValueError("바로가기 형식이 올바르지 않습니다.")
        name = data.get("name", "")
        target = data.get("target", "")
        kind = data.get("kind", "website")
        if not isinstance(name, str) or not name.strip() or len(name) > 80:
            raise ValueError("바로가기 이름은 1~80자로 입력해 주세요.")
        if not isinstance(target, str) or not target.strip() or len(target) > 4096:
            raise ValueError("바로가기 주소가 올바르지 않습니다.")
        if kind not in KINDS:
            raise ValueError("지원하지 않는 바로가기 종류입니다.")
        icon = data.get("icon", "link")
        color = data.get("color", "#3b82f6")
        entry_id = data.get("id")
        if not isinstance(icon, str) or len(icon) > 64:
            icon = "link"
        if not isinstance(color, str) or not __import__("re").fullmatch(r"#[0-9a-fA-F]{6}", color):
            color = "#3b82f6"
        if not isinstance(entry_id, str) or not entry_id or len(entry_id) > 64:
            entry_id = uuid.uuid4().hex
        return cls(name.strip(), target.strip(), kind, icon, color, entry_id)


def defaults() -> list[Entry]:
    return [
        Entry("ChatGPT", "https://chatgpt.com", icon="openai", color="#10a78d"),
        Entry("YouTube", "https://www.youtube.com", icon="youtube", color="#ff183d"),
        Entry("YT Music", "https://music.youtube.com", icon="youtubemusic", color="#ff183d"),
        Entry("Gmail", "https://mail.google.com", icon="gmail", color="#ffffff"),
        Entry("계산기", "calculator", "builtin", "calculator", "#738da7"),
        Entry("폴더", str(Path.home()), "folder", "folder", "#f5ba3d"),
    ]


def normalize_website(target: str) -> str:
    target = target.strip()
    if not target or any(ord(char) < 32 for char in target):
        raise ValueError("올바른 웹사이트 주소를 입력해 주세요.")
    if "://" not in target and not target.lower().startswith(("javascript:", "data:", "file:", "mailto:")):
        target = "https://" + target
    try:
        parts = urlsplit(target)
        _ = parts.port
    except ValueError as error:
        raise ValueError("웹사이트 주소의 형식을 확인해 주세요.") from error
    if parts.scheme.lower() not in {"https", "http"} or not parts.hostname:
        raise ValueError("http 또는 https 웹사이트 주소만 등록할 수 있습니다.")
    if parts.username or parts.password or any(char.isspace() for char in parts.netloc):
        raise ValueError("로그인 정보나 공백이 없는 웹사이트 주소를 입력해 주세요.")
    return target


def validate_entry(entry: Entry, *, check_exists: bool = True) -> Entry:
    entry = Entry.from_dict(asdict(entry))
    if entry.kind == "website":
        entry.target = normalize_website(entry.target)
    elif entry.kind == "installed":
        # A Shell AppUserModelID, never a command line, URL or relative traversal.
        import re
        if not re.fullmatch(r"[\w .!{}()\\:+@\-]+", entry.target) or ".." in entry.target or entry.target.startswith(("\\", ".")):
            raise ValueError("설치된 앱 목록에서 프로그램을 다시 선택해 주세요.")
    elif entry.kind == "builtin":
        if entry.target != "calculator":
            raise ValueError("지원하지 않는 기본 앱입니다.")
    else:
        expanded = os.path.expandvars(os.path.expanduser(entry.target))
        path = Path(expanded)
        if not path.is_absolute():
            raise ValueError("찾아보기에서 파일 또는 폴더를 선택해 주세요.")
        if entry.kind == "application":
            if path.suffix.lower() not in {".exe", ".lnk"}:
                raise ValueError("프로그램(.exe) 또는 바로가기(.lnk)를 선택해 주세요.")
            if check_exists and not path.is_file():
                raise ValueError("프로그램을 찾을 수 없습니다. 경로를 다시 선택해 주세요.")
        elif entry.kind == "folder" and check_exists and not path.is_dir():
            raise ValueError("폴더를 찾을 수 없습니다. 경로를 다시 선택해 주세요.")
        elif entry.kind == "file" and check_exists and not path.is_file():
            raise ValueError("파일을 찾을 수 없습니다. 경로를 다시 선택해 주세요.")
        entry.target = str(path)
    return entry


@dataclass
class Config:
    entries: list[Entry] = field(default_factory=defaults)
    side: str = "right"
    auto_hide: bool = True
    pinned: bool = False
    opacity: int = 100
    screen_name: str = ""
    y_ratio: float = 0.5
    monitor_mode: str = "primary"
    mode: str = "dial"
    dial_opacity: int = 22
    monitor_key: str = ""
    profiles: dict[str, dict] = field(default_factory=dict)
    monitor_names: dict[str, str] = field(default_factory=dict)
    shared_entries: bool = True
    open_mode: str = "click"
    shared_settings: bool = True

    def to_dict(self) -> dict:
        return {"schema_version": 1, **asdict(self)}

    def profile_data(self) -> dict:
        data = self.to_dict()
        return {key: data[key] for key in PROFILE_FIELDS}

    def for_monitor(self, key: str) -> "Config":
        data = self.to_dict()
        if not self.shared_settings:
            data.update(self.profiles.get(key, {}))
        if self.shared_entries:
            data["entries"] = self.to_dict()["entries"]
        return self.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        if not isinstance(data, dict) or data.get("schema_version", 1) != 1:
            raise ValueError("지원하지 않는 설정 파일입니다.")
        raw_entries = data.get("entries")
        if not isinstance(raw_entries, list) or len(raw_entries) > MAX_ENTRIES:
            raise ValueError("바로가기는 최대 100개까지 등록할 수 있습니다.")
        entries = [validate_entry(Entry.from_dict(item), check_exists=False) for item in raw_entries]
        ids = [entry.id for entry in entries]
        if len(ids) != len(set(ids)):
            raise ValueError("바로가기 ID가 중복되어 있습니다.")
        side = data.get("side", "right")
        if side not in {"left", "right"}:
            raise ValueError("사이드바 위치가 올바르지 않습니다.")
        opacity = data.get("opacity", 100)
        ratio = data.get("y_ratio", 0.5)
        if type(opacity) is not int or not 60 <= opacity <= 100:
            raise ValueError("불투명도는 60~100으로 지정해 주세요.")
        if not isinstance(ratio, (int, float)) or not 0 <= ratio <= 1:
            raise ValueError("사이드바 높이 위치가 올바르지 않습니다.")
        if not isinstance(data.get("screen_name", ""), str):
            raise ValueError("모니터 이름이 올바르지 않습니다.")
        for key in ("auto_hide", "pinned"):
            if type(data.get(key, key == "auto_hide")) is not bool:
                raise ValueError("설정 값이 올바르지 않습니다.")
        monitor_mode = data.get("monitor_mode", "specific" if data.get("screen_name") else "primary")
        if monitor_mode == "specific":  # Migrate the removed preview-only option.
            monitor_mode = "primary"
        mode = data.get("mode", "dial")
        open_mode = data.get("open_mode", "click")
        if open_mode not in {"click", "hover"}:
            raise ValueError("열기 방식이 올바르지 않습니다.")
        if monitor_mode not in {"primary", "all"} or mode not in {"bar", "dial"}:
            raise ValueError("모니터 또는 표시 모드가 올바르지 않습니다.")
        dial_opacity = data.get("dial_opacity", 22)
        key = data.get("monitor_key", "")
        profiles = data.get("profiles", {})
        names = data.get("monitor_names", {})
        shared_entries = data.get("shared_entries", False)
        shared_settings = data.get("shared_settings", False)
        if type(shared_settings) is not bool:
            raise ValueError("설정 공유 값이 올바르지 않습니다.")
        if type(shared_entries) is not bool:
            raise ValueError("바로가기 공유 설정이 올바르지 않습니다.")
        if type(dial_opacity) is not int or not 10 <= dial_opacity <= 90:
            raise ValueError("다이얼 배경 불투명도는 10~90으로 지정해 주세요.")
        if not isinstance(key, str) or len(key) > 128:
            raise ValueError("모니터 식별 정보가 올바르지 않습니다.")
        if not isinstance(profiles, dict) or len(profiles) > 32:
            raise ValueError("모니터별 설정은 최대 32개까지 보관합니다.")
        if not isinstance(names, dict) or len(names) > 32 or any(not isinstance(k, str) or not isinstance(v, str) or len(k) > 128 or len(v) > 256 for k, v in names.items()):
            raise ValueError("모니터 이름 정보가 올바르지 않습니다.")
        # Validate a profile without recursively accepting further profile maps.
        normalized = {}
        for profile_key, profile in profiles.items():
            if not isinstance(profile_key, str) or not 1 <= len(profile_key) <= 128 or not isinstance(profile, dict) or set(profile) - PROFILE_FIELDS:
                raise ValueError("모니터별 설정이 올바르지 않습니다.")
            base = {**data, **profile, "profiles": {}, "monitor_names": {}}
            valid = cls.from_dict(base).profile_data()
            normalized[profile_key] = {field: valid[field] for field in profile if not shared_settings and (field != "entries" or not shared_entries)}
        return cls(entries=entries, side=side, auto_hide=data.get("auto_hide", True), pinned=data.get("pinned", False),
                   opacity=opacity, screen_name=data.get("screen_name", ""), y_ratio=float(ratio), monitor_mode=monitor_mode,
                   mode=mode, dial_opacity=dial_opacity, monitor_key=key, profiles=normalized, monitor_names=names.copy(),
                   shared_entries=shared_entries, open_mode=open_mode, shared_settings=shared_settings)


class ConfigStore:
    def __init__(self, path: Path):
        self.path = path
        self.warning = ""

    @staticmethod
    def read(path: Path) -> Config:
        if path.stat().st_size > MAX_CONFIG_BYTES:
            raise ValueError("설정 파일이 너무 큽니다.")
        return Config.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def load(self) -> Config:
        if not self.path.exists():
            return Config()
        try:
            return self.read(self.path)
        except (OSError, ValueError, TypeError):
            backup = self.path.with_suffix(".bak.json")
            try:
                recovered = self.read(backup)
                self.warning = "설정 파일에 문제가 있어 마지막 백업을 불러왔습니다."
            except (OSError, ValueError, TypeError):
                recovered = Config()
                self.warning = "설정 파일을 읽을 수 없어 기본 바로가기를 불러왔습니다."
            # Retain corrupt input for recovery; never silently overwrite it.
            corrupt = self.path.with_name(f"settings.invalid-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}.json")
            try:
                shutil.copyfile(self.path, corrupt)
            except OSError:
                self.warning += " 원본 설정 파일은 현재 경로에 남아 있습니다."
            return recovered

    def save(self, config: Config) -> None:
        data = config.to_dict()
        Config.from_dict(data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                self.read(self.path)
            except (OSError, ValueError, TypeError):
                pass
            else:
                shutil.copyfile(self.path, self.path.with_suffix(".bak.json"))
        fd, temporary = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            Path(temporary).unlink(missing_ok=True)
