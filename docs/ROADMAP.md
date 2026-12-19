# Feuille de route — Renaissance communautaire

## Vision

Un utilisateur ouvre une URL, se connecte, retrouve ses amis, passe en plein écran et joue dans une arène 3D avec des armes modulaires, des skins et des maps créés avec la communauté. Une adaptation fidèle de Loadout avec ses contenus originaux dépendrait de droits à confirmer séparément.

## Jalons vérifiables

### M0 — Fondation (cette PR)
- [x] Nouveau dossier `web/` isolé de la préservation et licence MIT sur ce code.
- [x] Arène 3D procédurale, caméra à la troisième personne et commandes souris/clavier.
- [x] Serveur WebSocket avec mouvements et dégâts autoritaires ; deux fenêtres de navigateur peuvent rejoindre la même arène locale.
- [x] Interface de connexion **invitée** (pas de compte persistant), tirs, PV, scores et respawn.
- [x] Documentation, tests de logique et CI déclarée.
- [ ] Exécution réelle `npm install && npm test && npm run build` sur PC de développement.
- [ ] Test manuel deux navigateurs / deux machines et capture vidéo.

### M1 — Vertical slice jouable
- [ ] Performances stables et fluidité correcte sur un PC courant.
- [ ] Mouvement enrichi (saut, esquive), animations, feedback et audio originaux.
- [ ] Deux armes originales distinctes : tir instantané et projectile physique.
- [ ] Deux joueurs sur deux machines, kill/death/respawn, mesures de latence.

### M2 — Service en ligne
- [ ] Authentification par fournisseur fiable, profils pseudonymes, protections anti-abus.
- [ ] Comptes et données protégés (base SQL, migrations, secrets côté serveur).
- [ ] Matchmaking, salles et reconnexion, supervision et sauvegardes.
- [ ] Hébergement HTTPS/WSS, protection et modération.

### M3 — Jeu de contenu
- [ ] Système d'armes modulaires (pièces, propriétés et équilibre).
- [ ] Format de maps, éditeur et validation des créations communautaires.
- [ ] Équipements cosmétiques, skins et animations originaux ; règles de licence des contributions.
- [ ] Accessibilité, paramètres vidéo, localisation, manettes.

### M4 — Communauté et droits
- [ ] Contacter les ayants droit identifiés ; documenter les réponses et autorisations.
- [ ] Choisir le positionnement final : renaissance officielle autorisée ou jeu original spirituel indépendant.
- [ ] Plan de gouvernance des mainteneurs, releases, contributions, modération, dépenses d'hébergement.

## Principes non négociables

1. Toujours avoir un **jeu réellement jouable**, plutôt qu'un menu promettant des fonctions inexistantes.
2. Ne pas publier de fichiers originaux de Loadout ou de code tiers propriétaire.
3. Garder `main` stable et la préservation intacte. Tester les PR avant fusion.
4. Le serveur doit arbitrer les actions. Aucun client ne doit pouvoir se donner des PV ou téléporter son personnage.
5. Les comptes publics n'arrivent qu'avec les protections de sécurité et de confidentialité nécessaires.

## Décisions ouvertes

- Identité et nom final du jeu (le prototype s'appelle *Renaissance Arena*).
- Hébergement, budget, nom de domaine et politique de données.
- Détention des droits de la marque, du code et des ressources Loadout.
- Licence des outils historiques hors `web/`, distincte du MIT actuel.
