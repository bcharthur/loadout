# -*- coding: utf-8 -*-
"""Résumé local de BotWave pour Loadout Campaign Beta, Python 3.9+.
Lecture seule. Aucune connexion, aucun lancement du jeu, aucune extraction.
"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct

SHA='46038edffd8a87b66029627b0294ee9c0972185a5707497eb4fd6f0a2d649e2c'
ARC='5B5921D2.ARC'
BASE=Path(r'D:\Steam\steamapps\common\Loadout Beta\Data')
NAMES='''drillcavern drillcavernnight fath705 fissure fissurenight gliese581
gliese581night levelthree shattered spires thefreezer'''.split()
MARKS={
    'interface / traduction': ('scaleform','localization','localisation','tooltip','ui_','menu','font','hud','translation','stringtable'),
    'niveau / géométrie': ('mapname','levelname','levels/','maps/','terrain','worldgeometry','leveldata'),
    'IA / vagues': ('navmesh','waypoint','botspawn','spawnpoint','spawner','wavecount','waveindex','npcspawn','enemyspawn')
}
PAT=re.compile(rb'bot[ _.-]?waves?')
WIDE=re.compile(rb'b\x00o\x00t\x00(?:[ _.-]\x00)?w\x00a\x00v\x00e\x00(?:s\x00)?')
SEP=re.compile(r'[^a-z0-9]')
REPEAT=re.compile(r'[^a-z0-9_.\\/: -]+')
def rows(folder):
    data=(folder/'index.ind').read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA:
        raise ValueError("L'index ne correspond pas au build étudié.")
    pos=20
    for _ in range(struct.unpack_from('<I',data,16)[0]):
        name,num=struct.unpack_from('<24x12s8xI',data,pos)
        pos+=48
        if name.decode()==ARC:
            return sorted(struct.unpack_from('<II',data,pos+num*4+12*i) for i in range(num))
        pos+=16*num
    raise ValueError('Archive non référencée.')

def contexts(data):
    lower=data.lower()
    for rx,step in [(PAT,1),(WIDE,2)]:
        for m in rx.finditer(lower):
            start=m.start()
            a=max(start%step,start-100*step)
            b=min(len(data),m.end()+100*step)
            if step==1:
                s=lower[a:b].decode('ascii','replace')
            else:
                s=lower[a:b].decode('utf-16le','replace')
            left=(start-a)//step
            right=left+(m.end()-start)//step
            before=REPEAT.split(s[:left])[-1][-40:]
            after=REPEAT.split(s[right:])[0][:40]
            token=(before+s[left:right]+after).strip()
            yield token,s.replace('\\','/')

def analyse(data):
    tokens=set()
    nearby=set()
    linked=set()
    for t,s in contexts(data):
        tokens.add(t)
        for tag,words in MARKS.items():
            if any(w in s for w in words):
                nearby.add(tag)
        normalized=SEP.sub('',t)
        for n in NAMES:
            if n+'botwave' in normalized or 'botwave'+n in normalized or 'botwaves'+n in normalized:
                linked.add(n)
    return tokens,nearby,linked

def main(folder):
    table=rows(folder)
    path=folder/ARC
    if path.stat().st_size!=367876484:
        raise ValueError('Taille de l’archive différente du rapport.')
    labels,marks,names,tails=Counter(),Counter(),Counter(),Counter()
    hits=0
    with path.open('rb') as f:
        for start,size in table:
            f.seek(start)
            data=f.read(size)
            if len(data)!=size:
                raise ValueError('Lecture incomplète.')
            ts,hs,ns=analyse(data)
            if not ts:
                continue
            hits+=1
            labels.update(sorted(ts))
            marks.update(sorted(hs))
            names.update(sorted(ns))
            # Même fin de bloc = indice de réutilisation, sans conclure à un doublon.
            if size>=65536:
                tails[hashlib.sha256(data[-65536:]).digest()]+=1
    print(f"Entrées avec BotWave : {hits}/{len(table)}")
    print("Racines de noms associées à BotWave (indices) :",dict(names) or "aucune")
    print("Indices à proximité (par entrée, catégories non exclusives) :",dict(marks) or "aucun")
    print(f"Fins de 64 Kio distinctes : {len(tails)} sur {sum(tails.values())} entrées assez longues.")
    print("Libellés proches les plus fréquents (nombre d'entrées) :")
    for t,n in labels.most_common(15):
        print(f" {n:3}  {t}")
    print("Une mention ne démontre ni la présence du niveau complet ni un accès hors ligne.")
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=BASE)
    try:
        main(parser.parse_args().data)
    except (OSError,ValueError,struct.error) as e:
        raise SystemExit(str(e))
