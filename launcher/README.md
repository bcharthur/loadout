# Lanceur Loadout Reloaded (Windows 11)

Version reproductible de la configuration **jouable le 19 décembre 2026** sur le PC de développement. Une capture a montré le menu *Loadout Reloaded* et une partie active sur Drill Cavern. Ce dépôt ne fournit **ni client de jeu, ni patcher exécutable, ni émulateur Steam, ni DLL tierce**. Les droits d'accès aux fichiers du jeu restent à la charge de l'utilisateur.

## Démarrage

Depuis l'installation existante, double-cliquer sur :

- **LANCER_LOADOUT.cmd** : ouverture du jeu et du patcher. C'est l'option recommandée.
- **LANCER_BOTWAVE.cmd** : même démarrage, avec carte de démarrage \`drillcavern_botwave\`. *Expérimental* : utiliser le lanceur normal si cette option provoque un plantage.

Ou depuis PowerShell :

\`\`\`powershell
cd D:\Loadout\dev\launcher
.\Start-Loadout.ps1 -Mode Menu -CloseSteam
\`\`\`

Le script :
1. valide les chemins locaux et le profil SSE app 208090 ;
2. vérifie la présence de \`SSELoadout.dll\` à côté du **véritable** \`SSEOverlay.dll\` actif, et le copie localement s'il manque ;
3. crée/met à jour le \`settings.txt\` local du patcher pour \`api.loadout.rip\` ; garde une sauvegarde initiale \`settings.txt.backup-once\` et les favoris ;
4. demande à Steam de s'arrêter **normalement** avec \`-shutdown\` (sans forcer le processus ni modifier Defender) ;
5. démarre le patcher en premier, puis \`SSELauncher.exe -appid 208090\` pour ouvrir le profil déjà configuré ;
6. vérifie si \`Loadout.exe\` a réellement démarré. Si non, ouvre l'interface SSE pour un lancement manuel.

**Important :** le patcher reste ouvert dans une autre fenêtre et permet toujours de changer la carte. Il peut être nécessaire de cliquer une seule fois sur *Réessayer* dans Loadout après l'application des endpoints. Le script ne prétend pas simuler une authentification réussie avant que le jeu l'ait confirmée.

## Configuration locale attendue

\`\`\`text
D:\Loadout\
  dev\launcher\Start-Loadout.ps1
  reloaded-setup\client\Loadout\Loadout.exe
  reloaded-setup\tools\Loadout_Patcher.exe
  reloaded-setup\tools\SSELoadout.dll
  SmartSteamEmu\SSELauncher.exe
  SmartSteamEmu\SmartSteamEmu\launcher.ini
  SmartSteamEmu\SmartSteamEmu\SmartSteamEmu\Plugins\x86\SSEOverlay.dll
  SmartSteamEmu\SmartSteamEmu\SmartSteamEmu\Plugins\x86\SSELoadout.dll
\`\`\`

Le profil SSE existant doit cibler le client PC Loadout (\`Target\`), et contenir \`AppId = 208090\`. Les fichiers/dossiers de jeu ne doivent **pas** être copiés dans Git.

## Préservation et sécurité

Le chemin par défaut \`D:\Loadout\` peut être modifié avec \`-Root 'X:\AutreDossier'\`. Ne pas publier \`launcher.ini\`, \`settings.txt\`, identifiants, fichiers du jeu, DLL ni exécutables. Ne pas désactiver Microsoft Defender ou l'intégrité de la mémoire. L'option \`-CloseSteam\` évite toute terminaison forcée : si Steam ne s'arrête pas normalement, le script échoue explicitement. Les fichiers .cmd utilisent une politique PowerShell limitée au **processus démarré**, sans changer le réglage de sécurité du système.

Sources techniques : [Loadout Reloaded (GitLab)](https://gitlab.com/Bedebao/loadout-reloaded) et [SSELauncher](https://github.com/MAXBURAOT/SmartSteamEmu).

## Reproduire la preuve

Constat du 19/12/2026 : avec le client PC complet distinct de Campaign Beta, le plugin SSELoadout réellement chargé et le patcher sur \`api.loadout.rip\`, le jeu a atteint le menu *Loadout Reloaded* et une carte jouable. Cette observation est spécifique à l'environnement testé, pas une garantie de fonctionnement permanent de l'API communautaire.
