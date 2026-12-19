# Politique de sécurité

**Le prototype Web alpha n'est pas prêt pour une exposition Internet publique.** Il comporte des sessions invitées, sans authentification persistante, sans anti-DDoS et sans modération.

Pour signaler une vulnérabilité : utiliser **GitHub > Security > Report a vulnerability** si l'option de signalement privé est activée ; sinon contacter les mainteneurs hors d'une issue publique. Ne pas publier de secrets, jetons, données personnelles ou procédure d'exploitation active dans une issue.

Portée : tout le code du prototype `web/` et les outils de préservation maintenus par ce dépôt. Les services tiers, Steam et les serveurs communautaires indépendants restent hors de contrôle du projet.

Avant déploiement : HTTPS/WSS, contrôle d'origine des WebSockets, authentification, limitation par IP, gestion des abus, journalisation respectueuse de la vie privée, gestion de dépendances, sauvegardes et tests de charge.
