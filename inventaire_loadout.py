# -*- coding: utf-8 -*-
"""Inventaire local, Python 3.9+. Aucun fichier de jeu extrait ou modifié.
Structure des tables vérifiée contre IndexFile.cs et ArchiveFile.cs d'ARCExtractor.
Les signatures et les mots repérés sont des indices, pas des preuves de jouabilité.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import time

INDEX_SHA = '46038edffd8a87b66029627b0294ee9c0972185a5707497eb4fd6f0a2d649e2c'
EXCLUS = {'8D5F32E9.ARC','5559F403.ARC','64E812FB.ARC','A3F60204.ARC','E6B611D1.ARC'}
FORMATS = {
    b'DDS |\0\0\0':'DDS', b'\x89PNG\r\n\x1a\n':'PNG', b'\xff\xd8\xff':'JPEG',
    b'OggS\0':'Ogg', b'FSB4':'FMOD FSB4', b'FSB5':'FMOD FSB5',
    b'BKHD':'Wwise', b'Kaydara FBX Binary':'FBX', b'glTF':'GLB',
    b'\xabKTX 11\xbb\r\n\x1a\n':'KTX', b'\xabKTX 20\xbb\r\n\x1a\n':'KTX2',
    b'DXBC':'Shader DXBC', b'BIKi':'Bink', b'BIKf':'Bink',
    b'FWS':'Flash SWF', b'CWS':'Flash SWF', b'ZWS':'Flash SWF',
    b'GFX':'Scaleform', b'CFX':'Scaleform'
}
HINTS = ('botwave','bot_wave','bot wave','weaponcraft','tutorial','training',
         'shootingrange','sprite','texture','outfit','skeletal','skeleton',
         'animation','mesh','character','scaleform','levelname')
def index_table(path):
    b = path.read_bytes()
    if hashlib.sha256(b).hexdigest() != INDEX_SHA:
        raise ValueError("L'index ne correspond pas à la bêta analysée (448550).")
    magic,pad,n = struct.unpack_from('<QQI', b)
    if magic != 4123828222553821653 or pad or n!=24:
        raise ValueError("En-tête IND inattendu.")
    pos=20
    tables={}
    for _ in range(n):
        name,count=struct.unpack_from('<24x12s8xI',b,pos)
        pos+=48
        keys=struct.unpack_from(f'<{count}I',b,pos)
        pos+=4*count
        entries=list(struct.iter_unpack('<III',b[pos:pos+12*count]))
        pos+=12*count
        tables[name.decode('ascii')]=[(key,row[0],row[1]) for key,row in zip(keys,entries)]
    if pos+516!=len(b):
        raise ValueError("Taille de table inattendue.")
    return tables

def names(f,entries):
    """Lit les identifiants texte de la table interne, sans écrire les ressources."""
    f.seek(0)
    addr=struct.unpack('<I',f.read(4))[0]
    f.seek(addr)
    magic,count=struct.unpack('<QI',f.read(12))
    if magic!=5832969526958728389 or count!=len(entries):
        raise ValueError("en-tête ARC ou nombre d'entrées différent")
    # Lecture limitée aux métadonnées terminales.
    table=f.read(8*1024*1024)
    pos=0
    found={}
    for _ in range(count):
        key,start,size,flag=struct.unpack_from('<4I',table,pos)
        pos+=16
        end=table.find(b'\0',pos,pos+4096)
        if end<0 or end+13>len(table):
            raise ValueError("identifiant ARC illisible")
        found[(key,start,size)]=table[pos:end].decode('ascii','replace')
        pos=end+13
    return found

def inspect_archive(path,entries):
    signatures,markers,extensions=Counter(),Counter(),Counter()
    examples=[]
    invalid=unequal=0
    issue=None
    with path.open('rb') as f:
        size=path.stat().st_size
        try:
            labels=names(f,entries)
        except (ValueError,struct.error,OSError) as exc:
            issue=str(exc)
            labels={}
        for row in sorted(entries,key=lambda r:r[1]):
            key,start,length=row
            if start<4 or start+length>size:
                invalid+=1
                continue
            if labels and row not in labels:
                unequal+=1
            label=labels.get(row,'')
            ext=re.search(r'\.([a-z0-9]{2,6})$',label,re.I)
            if ext:
                extensions[ext.group(1).lower()]+=1
            f.seek(start)
            prefix=f.read(min(length,4096))
            kind=next((k for sig,k in FORMATS.items() if prefix.startswith(sig)),None)
            if prefix.startswith(b'RIFF') and prefix[8:12]==b'WAVE':
                kind='WAV'
            signatures[kind or 'inconnue']+=1
            sample=(label.encode('ascii','ignore')+b' '+prefix).lower()
            matches=[m for m in HINTS if m.encode() in sample or m.encode('utf-16le') in sample]
            markers.update(matches)
            if any(k.startswith('bot') for k in matches) and len(examples)<10:
                examples.append({'id':f'{key:08X}','nom':label[:128],'indices':matches})
    return dict(octets=size,entrees=len(entries),hors_limites=invalid,
                lecture_table=issue or 'OK',differences_table=unequal if not issue else None,
                signatures=dict(signatures),extensions=dict(extensions),indices=dict(markers),
                exemples_botwave=examples)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=Path(r'D:\Steam\steamapps\common\Loadout Beta\Data'))
    parser.add_argument('--index-seul',action='store_true')
    args=parser.parse_args()
    base=args.data.resolve()
    tables=index_table(base/'index.ind')
    total=sum(map(len,tables.values()))
    print(f"Index vérifié : {len(tables)} archives, {total} références.")
    if args.index_seul:
        for name,rows in tables.items():
            print(name,len(rows),'hors dépôt' if name in EXCLUS else 'dépôt bêta')
        return 0
    output=Path.cwd().resolve()
    if output==base or base in output.parents:
        raise ValueError("Lance le script depuis un dossier extérieur au dossier Data.")
    report={'build_steam':'448550','sha256_index':INDEX_SHA,'references':total,
            'hors_depot':sorted(EXCLUS),'absentes':[],'erreurs':{},'archives':{},
            'methode':'Signatures au début, mots dans les identifiants et les 4096 premiers octets. Indices uniquement.'}
    sigs,markers=Counter(),Counter()
    for name,rows in tables.items():
        path=base/name
        if not path.is_file():
            if name not in EXCLUS:
                report['absentes'].append(name)
            continue
        try:
            item=inspect_archive(path,rows)
        except OSError as exc:
            report['erreurs'][name]=str(exc)
            continue
        report['archives'][name]=item
        sigs.update(item['signatures'])
        markers.update(item['indices'])
        print(f"{name}  {len(rows):5} entrées | table {item['lecture_table']} | hors limites {item['hors_limites']}",flush=True)
    report.update(signatures=dict(sigs),indices=dict(markers))
    out=output/('inventaire_loadout_'+str(time.time_ns())+'.json')
    with out.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    print("Signatures :",dict(sigs))
    print("Indices textuels :",dict(markers))
    print("Rapport :",out)
    if report['absentes'] or report['erreurs']:
        print("Absentes du dépôt attendu :",report['absentes'],"Erreurs :",report['erreurs'])
        return 1
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,struct.error) as error:
        sys.exit(f"Inventaire interrompu : {error}")
