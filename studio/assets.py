"""Read the 2014 Loadout beta ARC/IND index, without modifying original files.

The archive layout is based on the publicly documented structures in
ARCExtractor's IndexFile.cs and ArchiveFile.cs. No game assets are shipped.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import hashlib
import re
import struct
from typing import Optional

INDEX_MAGIC = 4123828222553821653
ARC_MAGIC = 5832969526958728389
BETA_INDEX_SHA256 = "46038edffd8a87b66029627b0294ee9c0972185a5707497eb4fd6f0a2d649e2c"
TEXTURE_ARC = "EC65BBE1.ARC"
MAP_ARC = "5B5921D2.ARC"
MAX_ENTRY_BYTES = 48 * 1024 * 1024


@dataclass(frozen=True)
class Entry:
    asset_id: int
    offset: int
    size: int

    @property
    def key(self) -> str:
        return f"{self.asset_id:08X}"


@dataclass(frozen=True)
class Texture:
    id: str
    width: int
    height: int
    format: str
    mipmaps: int
    size_bytes: int

    def as_json(self):
        data = asdict(self)
        data["thumb"] = f"/api/texture/{self.id}/thumb.png"
        data["full"] = f"/api/texture/{self.id}/full.png"
        return data


def parse_index(blob: bytes, *, check_sha: bool = True) -> dict[str, list[Entry]]:
    if check_sha and hashlib.sha256(blob).hexdigest() != BETA_INDEX_SHA256:
        raise ValueError("Index non reconnu : attendu Loadout Campaign Beta build 448550")
    if len(blob) < 20:
        raise ValueError("Index tronqué")
    magic, padding, count = struct.unpack_from("<QQI", blob)
    if magic != INDEX_MAGIC or padding != 0 or count > 1000:
        raise ValueError("En-tête IND invalide")
    pos = 20
    result: dict[str, list[Entry]] = {}
    for _ in range(count):
        if pos + 48 > len(blob):
            raise ValueError("Table IND tronquée")
        name_bytes, n = struct.unpack_from("<24x12s8xI", blob, pos)
        pos += 48
        name = name_bytes.partition(b"\0")[0].decode("ascii", errors="strict")
        if not re.fullmatch(r"[0-9A-Fa-f]{8}\.ARC", name) or n > 30000:
            raise ValueError("Entrée d'archive inattendue")
        if pos + 16 * n > len(blob):
            raise ValueError("Nombre d'entrées hors index")
        keys = struct.unpack_from(f"<{n}I", blob, pos) if n else ()
        pos += 4 * n
        records = [Entry(key, *struct.unpack_from("<II", blob, pos + i * 12))
                   for i, key in enumerate(keys)]
        pos += 12 * n
        if name in result:
            raise ValueError("Archive dupliquée")
        result[name] = records
    return result


def dds_info(header: bytes) -> Optional[tuple[int, int, str, int]]:
    """Returns width, height, format, mip count for a DDS resource header."""
    if len(header) < 128 or header[:4] != b"DDS " or struct.unpack_from("<I", header, 4)[0] != 124:
        return None
    height, width = struct.unpack_from("<II", header, 12)
    mipmaps = struct.unpack_from("<I", header, 28)[0]
    if width == 0 or height == 0 or width > 16384 or height > 16384:
        return None
    fourcc = header[84:88]
    if fourcc == b"DX10" and len(header) >= 148:
        dxgi = struct.unpack_from("<I", header, 128)[0]
        fmt = {71: "BC1", 74: "BC2", 77: "BC3", 80: "BC4", 83: "BC5", 95: "BC6H", 98: "BC7"}.get(dxgi, f"DXGI-{dxgi}")
    else:
        fmt = fourcc.decode("ascii", "replace").strip("\0 ")
        if not fmt:
            fmt = "RGBA/RGB"
    return width, height, fmt, max(1, mipmaps)


class AssetLibrary:
    def __init__(self, data_directory: Path, *, check_sha: bool = True):
        self.data_directory = Path(data_directory)
        self.index = parse_index((self.data_directory / "index.ind").read_bytes(), check_sha=check_sha)
        self.textures: list[Texture] = []
        self.by_id: dict[str, Entry] = {}
        self.map_references: list[str] = []
        self._catalog_textures()
        self._catalog_map_references()

    def _catalog_textures(self):
        file = self.data_directory / TEXTURE_ARC
        if not file.is_file():
            raise FileNotFoundError(f"Archive de textures absente : {file}")
        with file.open("rb") as handle:
            total = file.stat().st_size
            for entry in self.index.get(TEXTURE_ARC, []):
                if entry.offset < 4 or entry.offset + entry.size > total:
                    continue
                handle.seek(entry.offset)
                parsed = dds_info(handle.read(min(148, entry.size)))
                if parsed is None:
                    continue
                key = entry.key
                # The archive is indexed by a 32-bit resource ID.
                if key in self.by_id:
                    continue
                w, h, fmt, mips = parsed
                self.textures.append(Texture(key, w, h, fmt, mips, entry.size))
                self.by_id[key] = entry

    def _catalog_map_references(self):
        file = self.data_directory / MAP_ARC
        if not file.is_file():
            return
        names = set()
        total = file.stat().st_size
        with file.open("rb") as handle:
            for entry in self.index.get(MAP_ARC, []):
                if entry.offset < 4 or entry.offset + entry.size > total:
                    continue
                handle.seek(entry.offset)
                # Names are metadata near the start of the dataset. This does not
                # claim to decode the playable level nor the bots' AI.
                chunk = handle.read(min(entry.size, 32768)).lower()
                for name in re.findall(rb"level_[a-z0-9_]{3,125}_leveldataset", chunk):
                    if b"botwave" in name:
                        names.add(name.decode("ascii", "replace"))
        self.map_references = sorted(names)

    def list_textures(self, search: str = "", format_name: str = "", minimum: int = 0):
        search = search.strip().upper()[:50]
        fmt = format_name.strip().upper()[:20]
        minimum = min(max(minimum, 0), 16384)
        return [t for t in self.textures if (not search or search in t.id)
                and (not fmt or t.format.upper() == fmt)
                and min(t.width, t.height) >= minimum]

    def read_dds(self, key: str) -> bytes:
        if not re.fullmatch(r"[0-9A-F]{8}", key) or key not in self.by_id:
            raise KeyError("Texture inconnue")
        entry = self.by_id[key]
        if entry.size > MAX_ENTRY_BYTES:
            raise ValueError("Texture trop volumineuse pour un aperçu sécurisé")
        path = self.data_directory / TEXTURE_ARC
        with path.open("rb") as handle:
            handle.seek(entry.offset)
            result = handle.read(entry.size)
        if len(result) != entry.size or not result.startswith(b"DDS "):
            raise ValueError("Lecture DDS incomplète")
        return result

    @lru_cache(maxsize=256)
    def preview(self, key: str, *, full: bool = False) -> bytes:
        try:
            from PIL import Image, UnidentifiedImageError
        except ImportError as exc:
            raise RuntimeError("Installer Pillow : python -m pip install Pillow") from exc
        # A decompression bomb guard is useful even for a locally owned archive.
        Image.MAX_IMAGE_PIXELS = 70_000_000
        dds = self.read_dds(key)
        with Image.open(BytesIO(dds)) as opened:
            opened.load()
            if full and opened.width * opened.height > 32_000_000:
                raise ValueError("Image trop grande pour exporter en pleine résolution")
            image = opened.convert("RGBA")
        try:
            if not full:
                image.thumbnail((360, 360), Image.Resampling.LANCZOS)
            output = BytesIO()
            image.save(output, format="PNG", optimize=False)
            return output.getvalue()
        finally:
            image.close()
