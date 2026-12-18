# PATCH 0.2 — Loadout Asset Studio + BotWave Lab

## Ce que le patch permet vraiment

1. Ouvrir un **catalogue visuel** des **véritables textures DDS** de votre installation Steam Loadout Campaign Beta (build 448550), depuis un serveur HTTP local.
2. Prévisualiser les textures avec zoom, filtrer par identifiant, format DDS ou dimensions, et exporter une **variante de couleur PNG** sans altérer les ressources Steam.
3. Voir les références aux datasets `BotWave` connues dans l'archive de la bêta.
4. Jouer à une **arène 2D originale** contre des bots directement dans le navigateur, pour éprouver un premier prototype de gameplay ; **ce n'est pas Loadout original**.
5. Relever les points d’entrée de l’exécutable (domaines, noms de cartes et architecture) **en lecture seule**, pour le prochain travail d’interopérabilité.
6. Exécuter des tests unitaires reproductibles (aucun fichier Steam requis pour les tests).

**Ce patch n'ouvre pas le menu du jeu original, ne change pas l'authentification Steam et ne rend pas les cartes BotWave de Loadout jouables.** Il permet enfin un travail concret sur les ressources et un premier gameplay original, sans promettre une compatibilité non démontrée.

## Installation sur Windows / PyCharm

La branche de travail doit être `develop`, et le dossier doit être `D:\Loadout\dev`.

1. Faire une sauvegarde ou utiliser `git status` pour s'assurer de ne pas perdre de changements locaux.
2. Extraire le ZIP **dans `D:\Loadout\dev`**, en conservant la structure des dossiers (`studio`, `tests`, etc.).
3. Dans PowerShell :

```powershell
cd D:\Loadout\dev
git switch develop
.\INSTALLER_PATCH.ps1
.\.venv\Scripts\python.exe .\asset_studio.py
```

Ou, sans installer par le script :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-studio.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\asset_studio.py
```

Le navigateur s'ouvrira sur `http://127.0.0.1:8767/`. L'arène originale se trouve à `http://127.0.0.1:8767/arena`.

Si la bibliothèque Steam est ailleurs :

```powershell
.\.venv\Scripts\python.exe .\asset_studio.py --data "X:\Steam\steamapps\common\Loadout Beta\Data"
```

Le serveur n'écoute que sur `127.0.0.1`, ne demande pas les droits administrateur et ne modifie aucun fichier d'origine. Ne pas ouvrir ce port sur Internet.

## Pousser sur GitHub (uniquement après vérification)

```powershell
git status --short
git add asset_studio.py client_probe.py studio/ requirements-studio.txt tests/test_asset_studio.py README_PATCH.md INSTALLER_PATCH.ps1
git commit -m "feat: add local DDS Asset Studio and playable bot arena prototype"
git push origin develop
```

La branche `main` n'est pas modifiée.

## Prochaine vraie étape vers le jeu d'origine

Le client Steam bêta `238590` et l'API Reloaded ne sont pas compatibles à ce jour. Même une redirection de l'API ne garantit pas la jouabilité sans moteur de session. Les références `level_..._botwave_..._leveldataset` prouvent l'existence de métadonnées, pas que les cartes soient localement utilisables. Il faudra faire de l'ingénierie d'interopérabilité et tester chaque hypothèse sur le poste Windows. Ne pas redistribuer les ressources propriétaires.

### Diagnostic supplémentaire du client PC (lecture seule)

```powershell
.\.venv\Scripts\python.exe .\client_probe.py
```

Il vérifie le SHA256 de `Loadout.exe`, détecte son architecture PE et recherche des chaînes réseau ou de niveaux. Le rapport reste dans `reports/client_probe.json` (ignoré par `.gitignore`). Il ne permet pas à lui seul d'ouvrir l'accueil du jeu : les décalages de fichier ne sont pas des adresses de mémoire de processus.
