# Loadout — laboratoire de préservation

Outils de diagnostic locaux pour étudier une installation Steam existante de Loadout Campaign Beta, sans modifier l'exécutable ni extraire ou redistribuer ses ressources.

## État du projet

| Composant | État observé |
|---|---|
| Client Steam Campaign Beta (app 238590, build 448550) | Installé, écran titre accessible, connexion échouée |
| Client Steam complet (app 208090) | Licence non disponible sur le compte testé |
| API communautaire V1 | Test HTTP local réussi, build annoncé 485174 |
| Archives de la bêta | 19 archives présentes ; 24 référencées par l'index |
| Références BotWave | 60 entrées détectées dans l'archive étudiée |
| Partie hors ligne avec bots | Non démontrée |

L'API communautaire n'est pas le moteur de jeu ni un serveur de simulation de partie. La présence de références aux niveaux ne garantit pas qu'ils soient complets ou jouables.

## Développement

- Python 3.9+ : outils de diagnostic, bibliothèque standard uniquement. IDE recommandé : PyCharm.
- JavaScript / Node.js (Express) : API communautaire étudiée séparément ; WebStorm.
- C++ : utilitaire tiers Windows de Reloaded, distinct du moteur original ; CLion.
- C# : extracteur tiers ARCExtractor, distinct de ce dépôt ; Rider.

### Installer les outils sous Windows

```powershell
git clone https://github.com/bcharthur/loadout.git D:\Loadout\dev
cd D:\Loadout\dev
py -m venv .venv
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Ouvrir D:\Loadout\dev dans PyCharm et sélectionner .venv\Scripts\python.exe comme interpréteur.

### Outils

Exécuter depuis le dépôt, en dehors du dossier d'installation du jeu :

```powershell
python inventaire_loadout.py --index-seul
python inventaire_loadout.py
python verifier_botwave.py
python contexte_botwave.py
```

Les valeurs par défaut correspondent à la bibliothèque Steam D:\Steam et à la bêta build 448550. L'option `--data` permet de choisir le dossier Data d'une installation compatible. Les rapports sont générés en local et exclus de Git.

Le script `loadout_local.py` teste une copie locale existante de l'API V1 dans D:\Loadout\api-test, avec Node.js et dépendances installés, écoute limitée à 127.0.0.1:9880. Il vérifie uniquement deux routes HTTP de lecture. En mode normal, il demande ensuite à Steam de lancer le client officiel sans reconfigurer sa connexion.

```powershell
python loadout_local.py --test-api
```

L'API elle-même n'est pas incluse. Toute modification du client, de ses contrôles d'accès, du réseau ou des protections de licence est hors périmètre.

## Sources étudiées séparément

- [Loadout Reloaded](https://gitlab.com/Bedebao/loadout-reloaded) : projet communautaire indépendant, archive source portant une licence AGPL-3.0. Aucun de ses binaires, archives de jeu ou codes de patch n'est redistribué ici.
- [ARCExtractor](https://github.com/cuzitsjonny/ARCExtractor) : référence pour les structures de tables d'archives.

Les exécutables, ressources originales, journaux de compte et archives tierces restent locaux. Pour une évolution jouable indépendante sur navigateur, les personnages, armes, cartes, interface et médias devront être originaux ou correctement autorisés.
