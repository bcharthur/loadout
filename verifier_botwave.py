# -*- coding: utf-8 -*-
"""Compare les noms BotWave de la liste de Reloaded à une archive de la bêta.
Python 3.9+, uniquement bibliothèque standard. Lecture seule, aucune extraction.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import time
from collections import Counter

DATA = Path(r"D:\Steam\steamapps\common\Loadout Beta\Data")
FILE = "5B5921D2.ARC"
SHA = "46038edffd8a87b66029627b0294ee9c0972185a5707497eb4fd6f0a2d649e2c"
MAPS = """drillcavern_botwave drillcavern_night_botwave fath_705_botwave
fissure_botwave fissurenight_botwave gliese_581_botwave gliese_581_night_botwave
level_three_botwaves shattered_botwave spires_botwave thefreezer_botwaves""".split()
# Les limites évitent de compter par exemple "fissure_botwave2" comme nom exact.
PATTERNS = [(name, re.compile(rb"(?<![a-z0-9_])"+name.encode()+rb"(?![a-z0-9_])"))
            for name in MAPS]
BT = re.compile(rb"bot[ _-]?waves?")
MARKERS = ("scaleform","tutorial","shooting_gallery_solo","training","texture",
           "localization","localisation","weaponcrafting","spawn","waypoint","navmesh")

def table(data):
    raw = (data/"index.ind").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Index différent de celui de la bêta 448550 étudiée.")
    p=20
    for _ in range(struct.unpack_from("<I",raw,16)[0]):
        name,n=struct.unpack_from("<24x12s8xI",raw,p)
        p+=48
        if name.decode("ascii")==FILE:
            keys=struct.unpack_from(f"<{n}I",raw,p)
            return sorted([(k,*struct.unpack_from("<II",raw,p+4*n+12*i))
                           for i,k in enumerate(keys)],key=lambda row:row[1])
        p+=16*n
    raise ValueError("Archive absente de l'index.")

def inspect_entry(block):
    # La suppression des octets nuls est limitée aux paires UTF-16LE.
    views=[block.lower()]
    if b'b\x00o\x00t\x00' in views[0] or b'b\x00o\x00t' in views[0]:
        views.append(b'\n'.join(re.findall(rb'(?:[\x20-\x7e]\x00){3,}',views[0])).replace(b'\x00',b''))
    names=set()
    hints=set()
    first=None
    for view in views:
        if not BT.search(view):
            continue
        names.update(name for name,rx in PATTERNS if rx.search(view))
        hints.update(tag for tag in MARKERS if tag.encode() in view)
    for term in (b'botwave',b'bot_wave',b'bot wave',b'bot-wave'):
        for encoded in (term,term.decode().encode("utf-16le")):
            pos=views[0].find(encoded)
            if pos>=0 and (first is None or pos<first):
                first=pos
    if first is None and not names:
        return None
    return dict(noms_exacts=sorted(names),autres_indices=sorted(hints),
                detection_debut=first is not None and first<4096)

def scan(data):
    rows=table(data)
    arc=data/FILE
    total=arc.stat().st_size
    if total!=367876484:
        raise ValueError(f"Taille d'archive inattendue ({total} octets).")
    entries=[]
    with arc.open('rb') as f:
        for i,(ident,start,length) in enumerate(rows,1):
            if start<4 or start+length>total:
                raise ValueError("Entrée hors limites.")
            f.seek(start)
            block=f.read(length)
            if len(block)!=length:
                raise ValueError("Lecture incomplète.")
            # Fenêtres chevauchantes pour limiter la mémoire sur les gros blocs.
            result=None
            for off in range(0,length,1024*1024):
                part=block[max(0,off-256):off+1024*1024+256]
                sub=inspect_entry(part)
                if sub is None:
                    continue
                if result is None:
                    result=dict(noms_exacts=[],autres_indices=[],detection_debut=False)
                for key in ('noms_exacts','autres_indices'):
                    result[key]=sorted(set(result[key]).union(sub[key]))
                if off==0:
                    result['detection_debut']=sub['detection_debut']
            if result is not None:
                entries.append(dict(id=f'{ident:08X}',taille=length,**result))
            if i%50==0:
                print(f"{i}/{len(rows)} entrées lues",flush=True)
    counts=Counter(name for e in entries for name in e["noms_exacts"])
    return dict(archive=FILE,build="448550",entrees_lues=len(rows),entrees_botwave=len(entries),
                references_par_nom={name:counts[name] for name in MAPS},details=entries,
                limites="Noms en clair ASCII ou UTF-16LE. Une référence ne prouve pas qu'une carte soit jouable. Les données compressées peuvent échapper au test.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=DATA)
    args=parser.parse_args()
    base=args.data.resolve()
    if base==Path.cwd() or base in Path.cwd().parents:
        raise ValueError("Lancer hors du dossier Data.")
    report=scan(base)
    output=Path.cwd()/f"botwave_{time.time_ns()}.json"
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    counts=report['references_par_nom']
    print("Entrées mentionnant BotWave :",report["entrees_botwave"])
    print("Noms distincts repérés :",sum(n>0 for n in counts.values()),"/",len(counts))
    for name,n in counts.items():
        if n: print(f"  {name} : {n} entrée(s)")
    print("Rapport :",output)
    print(report["limites"])

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,struct.error) as error:
        raise SystemExit(f"Vérification interrompue : {error}")
