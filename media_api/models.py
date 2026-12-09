from dataclasses import dataclass, field
from typing import List


@dataclass
class ClientUrl:
    label: str
    url: str


@dataclass
class DetailLink:
    url: str


@dataclass
class VideoRecord:
    so: int
    t: str
    y: int
    g: str
    c: str
    tg: str
    section: str  # bollywood | hollywood | series
    s: str = "0"
    co: int = 1
    f: int = 0
    l: int = 0
    ci: str = "0"
    detail: List[DetailLink] = field(default_factory=list)
    clientUrls: List[ClientUrl] = field(default_factory=list)


@dataclass
class LiveTvRecord:
    s: int
    t: str
    url: str
    c: str
    ca: int = 3
    r: str = ""
    l: str = ""
    a: str = ""
