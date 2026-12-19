# Loadout — renaissance communautaire

**Objectif : un jeu 3D multijoueur accessible depuis un site Web, avec de nouvelles armes, cartes, skins et animations conçus avec la communauté.**

Ce dépôt public rassemble deux chantiers complémentaires :
- **Renaissance Arena** (`web/`) : un **nouveau prototype original**, jouable dans un navigateur sans installer le jeu Windows ni utiliser de patcher. C'est notre laboratoire pour construire un futur jeu en ligne.
- **Préservation de Loadout** (scripts Python et `studio/`) : outils d'analyse, ancien prototype BotWave Lab 2D et documentation historique. Ces outils sont conservés sans suppression.

> **État au 19 décembre 2026 :** le jeu Loadout original, avec Reloaded, a réellement été lancé jusqu'à une partie avec des bots sur un PC Windows. Le code du prototype Web a été ajouté dans cette branche, mais **il n'est pas encore testé sur ton navigateur ni hébergé publiquement**. Ce sont deux applications distinctes.

## Jouer au prototype Web en local

**Prérequis : Node.js >= 22.12 et npm.**

```powershell
git clone https://github.com/bcharthur/loadout.git
cd loadout
git switch feature/web-renaissance-foundation
cd web
npm install
npm run dev
```

Ouvrir **http://127.0.0.1:5173** et choisir un pseudonyme invité. Ouvrir un deuxième onglet ou navigateur sur le même PC pour rejoindre la même arène.

- **ZQSD / WASD** : déplacement ; **souris** : visée ; **clic gauche** : tir.
- **F** : plein écran ; **Échap** : libérer la souris.
- Mouvements, collisions, dégâts, éliminations et réapparitions calculés par le serveur. Tableau des scores partagé.

Pour exécuter une version compilée **en local** :

```powershell
npm test
npm run build
npm start
```

Ouvrir ensuite **http://127.0.0.1:3001**.

Le formulaire actuel utilise un **pseudo invité**, pas un compte persistant. Le serveur écoute par défaut sur 127.0.0.1. **Ne pas publier le prototype sur Internet** avant la mise en place d'authentification, de contrôle d'origine WebSocket, de modération et de protections anti-abus.

Architecture détaillée : [web/README.md](web/README.md).

## Feuille de route

| Jalon | Résultat souhaité | État |
|---|---|---|
| M0 — Fondation | Arène 3D, deux navigateurs, déplacements et combat en réseau | Code disponible, tests navigateur à faire |
| M1 — Vertical slice | Contrôles fluides, armes originales distinctes, animation et audio | À réaliser |
| M2 — Service en ligne | Comptes, profils, matchmaking, serveurs sécurisés et modération | À réaliser |
| M3 — Communauté | Création de maps, skins, équipements, armes modulaires et éditeur | À réaliser |
| M4 — Droits & gouvernance | Clarifier les droits sur Loadout et le positionnement final du jeu | À réaliser |

Feuille de route détaillée : [docs/ROADMAP.md](docs/ROADMAP.md).

## Structure

```text
web/               Nouveau prototype navigateur : Three.js, Node.js, WebSockets
studio/            Laboratoire de préservation et ancien prototype 2D
tests/             Tests Python de préservation
docs/              Historique, décisions et feuille de route
.github/           CI et modèles communautaires
```

Le README original est conservé **tel quel** dans [docs/PRESERVATION.md](docs/PRESERVATION.md). Le lanceur Windows fonctionnel est documenté séparément dans la [PR #1](https://github.com/bcharthur/loadout/pull/1) ; il n'est pas requis pour jouer au prototype Web.

## Contribuer

Développeurs, artistes 3D, animateurs, level designers, spécialistes réseau, testeurs, traducteurs : toutes les contributions sont bienvenues. Lire [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md). Les fonctionnalités passent par une PR relue vers `develop` ; `main` reste stable.

Le code nouveau de `web/` est sous [licence MIT](web/LICENSE). Les outils historiques ne sont **pas automatiquement** sous MIT.

## Propriété intellectuelle

*Loadout* est une œuvre protégée. La fermeture du jeu ne rend pas sa marque, ses personnages, cartes, modèles, textures, sons ni son moteur libres de droits. **Aucun fichier original du jeu, DLL tierce ou archive Steam n'est distribué.** Le prototype Web utilise des modèles et visuels temporaires originaux.

Une renaissance fidèle sous la marque et avec les assets d'origine exigerait de clarifier les ayants droit et d'obtenir les autorisations appropriées. Sinon, le projet évoluera en un jeu multijoueur original, indépendant et inspiré du principe des armes modulaires.

**Priorité : du gameplay réellement jouable, mesuré et testé — pas une vitrine sans jeu.**
