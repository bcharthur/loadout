# Renaissance Arena — prototype navigateur (alpha 0.1)

Une nouvelle arene 3D multijoueur **originale** a la troisieme personne, jouable directement dans Chrome/Edge/Firefox via WebGL. Aucun telechargement du jeu original, aucun patcher, aucun compte Steam.

**Etat : code initial du prototype.** A tester sur les navigateurs Windows, Linux et mobiles compatibles WebGL. Ce n'est pas encore un service public ni une reconstruction fidele de Loadout.

## Demarrage local

Prerequis : Node.js >= 22.12 et npm.

```powershell
cd D:\Loadout\dev\web
npm install
npm run dev
```

Ouvrir **http://127.0.0.1:5173**. Ouvrir aussi l'URL dans une seconde fenetre / un second navigateur ; rejoindre avec deux pseudonymes : les deux personnages apparaissent dans la meme arene. Le serveur WebSocket ecoute en parallele sur 127.0.0.1:3001, et Vite transmet /ws par proxy.

Pour simuler une livraison locale sans Vite :

```powershell
npm run build
npm start
```

Ouvrir **http://127.0.0.1:3001**.

## Commandes

- ZQSD / WASD ou fleches : deplacement
- Deplacement souris (apres clic dans la fenetre) : orientation
- Clic gauche : tir continu
- Echap : liberer le pointeur
- F : plein ecran

## Fonctions actuellement implementees

- Rendu 3D WebGL avec Three.js, scene 100 % procedurale, personnages stylises temporaires.
- Salle partagee jusqu'a 12 joueurs, connexion WebSocket, pseudonymes invites sans stockage.
- Mouvements, collisions contre murs/obstacles et degats **calculés cote serveur**.
- Tir hitscan, cadence limitee, 100 PV, eliminations, respawn, tableau de scores et evenements.
- Tests Node natifs sur les regles du gameplay.

## Architecture

```text
web/
  src/main.js           Client 3D, interface, saisie
  src/style.css         Menus et HUD
  index.html            Point d'entree
  server/game.js        Regles deterministes et collisions
  server/index.js       Serveur HTTP + WebSocket, 20 ticks/s
  scripts/dev.mjs       Lance le serveur et Vite
  tests/game.test.js    Tests de la simulation
```

**Important :** le serveur ne doit pas etre publie sur Internet en l'etat : pas d'authentification, de moderation, de protection contre le DDoS ni de base de donnees. Il ecoute par defaut sur l'interface locale 127.0.0.1 uniquement. Pour un reseau prive de confiance, une exposition LAN est possible en configurant explicitement `HOST` et `ALLOW_LAN=1`, avec configuration du client Web a adapter. Les parties locales n'ont pas de progression sauvegardee.

## Prochaines etapes

1. Tests sur deux PC reels, mesure des performances et correction de la latence.
2. Comptes securises, profils et bases de donnees : pseudonyme invite **n'est pas un login**.
3. Matchmaking, serveurs de parties separes, reconnexion, protection anti-triche.
4. Vrai modele de mouvement, physique de projectiles, armes modulaires, animations.
5. Outils communautaires pour importer des **assets originaux sous licences compatibles**, niveaux et skins.
6. Deploiement securise HTTPS/WSS, observabilite, moderation, protection des donnees.

## Droit d'auteur et licence

Ce code et les assets proceduraux sont nouveaux et places sous la [licence MIT](LICENSE). Ils ne sont pas affilies a Edge of Reality. L'utilisation du nom *Loadout*, de ses personnages, de ses cartes ou de ses ressources historiques dans un jeu public devra faire l'objet d'une verification et, si necessaire, d'autorisations des ayants droit. Le depot de preservation existant reste distinct du prototype `web/`.
