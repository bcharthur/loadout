"""Read-only inspection of Loadout.exe endpoints and local level names.

This produces offsets that can inform a compatibility study. It does NOT patch
memory, rewrite the executable, forge sessions or launch an offline match.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
from datetime import datetime, timezone

EXE = Path(r"D:\Steam\steamapps\common\Loadout Beta\Loadout.exe")
KNOWN_SHA256 = "94202220bd172a47f6d0e2dfa2a501e9ce36b6a0cf46646cf368036de143f429"
PATTERNS = (
    "uberent.com", "ues.loadout.com", "mm2.loadout.com",
    "api.loadout.rip", "shooting_gallery_solo",
    "botwave", "botwaves", "training", "offline",
)


def pe_machine(data: bytes):
    if len(data) < 64 or data[:2] != b'MZ':
        return "Non PE"
    offset = struct.unpack_from('<I', data, 0x3c)[0]
    if offset + 6 > len(data) or data[offset:offset+4] != b'PE\x00\x00':
        return "En-tête PE invalide"
    machine = struct.unpack_from('<H', data, offset + 4)[0]
    return {0x14c: "x86 (32 bits)", 0x8664: "x64 (64 bits)"}.get(machine, f"0x{machine:04X}")


def scan(data: bytes):
    result = {}
    for pattern in PATTERNS:
        found = []
        for encoding in ("ascii", "utf-16le"):
            needle = pattern.encode(encoding)
            offset = 0
            while len(found) < 60:
                pos = data.find(needle, offset)
                if pos < 0:
                    break
                found.append({"offset_hex": f"0x{pos:X}", "encoding": encoding})
                offset = pos + len(needle)
        result[pattern] = found
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=EXE)
    parser.add_argument('--out', type=Path, default=Path('reports/client_probe.json'))
    args = parser.parse_args()
    binary = args.exe.read_bytes()
    sha = hashlib.sha256(binary).hexdigest()
    report = {
        "analysis_time_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": sha, "size_bytes": len(binary),
        "verified_beta_build": sha == KNOWN_SHA256,
        "architecture": pe_machine(binary),
        "strings": scan(binary),
        "disclaimer": "Scan en lecture seule. Pas de preuve d'un mode offline. Aucun fichier modifié.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f"Executable : {len(binary):,} octets | {report['architecture']}")
    print('SHA256 correspond au build fourni :', report['verified_beta_build'])
    for name, matches in report['strings'].items():
        print(f"  {name:24s} {len(matches)} occurrence(s)")
    print('Rapport local :', args.out.resolve())
    print('Lecture seule : le client Steam est inchangé.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
