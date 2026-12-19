# Contribuer à la renaissance de Loadout

Bienvenue ! Le projet a deux volets : la **préservation historique** (outils Python dans la racine et `studio/`) et le **nouveau prototype Web original** dans `web/`.

## Première contribution

1. Ouvrir une issue pour décrire un bug ou proposer une fonctionnalité.
2. Créer une branche depuis `develop` ; ne jamais pousser directement sur `main`.
3. Développer une petite modification ciblée, accompagnée de tests lorsque c'est pertinent.
4. Pour `web/` : lancer `npm install`, `npm test` et `npm run build`.
5. Ouvrir une pull request en décrivant le comportement observé, les tests, les captures et les limites.
6. Attendre la revue : pas de fusion automatique sans validation.

## Les contributions recherchées

- Client 3D, UI/UX, compatibilité navigateur et accessibilité.
- Gameplay, contrôles, armes modulaires **originales**, physique et animations.
- Réseau, sécurité applicative, backend, matchmaking et tests de charge.
- Création de niveaux, modèles 3D, skins, audio et autres ressources **dont les droits sont clairs**.
- Documentation, traduction, tests sur différents appareils.

## Propriété intellectuelle

Ne jamais joindre les exécutables ou archives originaux de Loadout, ses textures, modèles, animations, sons, données issues de Steam, clés ou informations de compte. Ne pas importer de contenus tirés d'un autre jeu sans licence ou autorisation explicite. Indiquer dans chaque PR l'origine et la licence des ressources tierces utilisées.

Le code nouveau de `web/` est sous MIT (voir `web/LICENSE`). Le reste du dépôt historique n'est **pas automatiquement** placé sous MIT : contacter les mainteneurs pour toute réutilisation hors du périmètre `web/`.

## Qualité et sécurité

Le serveur arbitre les mouvements et les dégâts ; le client ne doit jamais pouvoir définir ses PV ou sa position. Limiter la consommation réseau, éviter l'injection HTML, ne jamais stocker de mots de passe dans le dépôt. Avant toute mise en ligne publique : authentification, modération, HTTPS/WSS, protection anti-abus, politique de conservation et sauvegardes.

Lisez [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) et [SECURITY.md](SECURITY.md).
