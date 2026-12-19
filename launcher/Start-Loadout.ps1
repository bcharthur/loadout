# Lanceur local Loadout Reloaded - Windows PowerShell 5.1
# Aucun binaire tiers, fichier de jeu, identifiant ou certificat n'est telecharge.
[CmdletBinding()]
param(
    [ValidateSet('Menu', 'BotWave')]
    [string]$Mode = 'Menu',
    [switch]$CloseSteam,
    [string]$Root = 'D:\Loadout'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Require-File([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Fichier manquant : $Path"
    }
}

try {
    $gameExe   = Join-Path $Root 'reloaded-setup\client\Loadout\Loadout.exe'
    $toolsDir  = Join-Path $Root 'reloaded-setup\tools'
    $patcher   = Join-Path $toolsDir 'Loadout_Patcher.exe'
    $pluginSrc = Join-Path $toolsDir 'SSELoadout.dll'
    $sseDir    = Join-Path $Root 'SmartSteamEmu'
    $launcher  = Join-Path $sseDir 'SSELauncher.exe'
    $profile   = Join-Path $sseDir 'SmartSteamEmu\launcher.ini'
    $activePluginDir = Join-Path $sseDir 'SmartSteamEmu\SmartSteamEmu\Plugins\x86'
    $settings  = Join-Path $toolsDir 'settings.txt'

    foreach ($file in @($gameExe, $patcher, $pluginSrc, $launcher, $profile)) {
        Require-File $file
    }

    $profileText = Get-Content -LiteralPath $profile -Raw
    if ($profileText -notmatch '(?im)^\s*AppId\s*=\s*208090\s*$' -or
        $profileText.IndexOf($gameExe, [System.StringComparison]::OrdinalIgnoreCase) -lt 0) {
        throw "Profil SSE invalide : configure Loadout.exe et AppId=208090 dans SSELauncher."
    }

    if (Get-Process -Name 'Loadout' -ErrorAction SilentlyContinue) {
        throw "Loadout est deja en cours. Ferme-le avant de relancer le patcher."
    }
    if (Get-Process -Name 'Loadout_Patcher' -ErrorAction SilentlyContinue) {
        throw "Un patcher est deja en cours. Ferme-le avant de relancer."
    }

    # Le plugin actif a ete identifie par la DLL SSEOverlay chargee dans le jeu.
    # Ne pas utiliser le niveau de dossier Plugins\x86 situe plus haut.
    Require-File (Join-Path $activePluginDir 'SSEOverlay.dll')
    $pluginDst = Join-Path $activePluginDir 'SSELoadout.dll'
    if (-not (Test-Path -LiteralPath $pluginDst -PathType Leaf)) {
        Copy-Item -LiteralPath $pluginSrc -Destination $pluginDst
        Write-Host "[OK] Plugin SSELoadout copie dans le repertoire actif."
    } else {
        Write-Host "[OK] Plugin SSELoadout present."
    }

    # Le patcher utilise 6 lignes : endpoint, carte de demarrage, carte custom,
    # favoris 1, 2 et 3. Conserver les favoris et sauvegarder le fichier initial.
    $fields = @('', '', '', '', '', '')
    if (Test-Path -LiteralPath $settings -PathType Leaf) {
        $old = @(Get-Content -LiteralPath $settings)
        for ($i = 0; $i -lt [Math]::Min(6, $old.Count); $i++) {
            $fields[$i] = [string]$old[$i]
        }
    }
    $desiredMap = if ($Mode -eq 'BotWave') { 'drillcavern_botwave' } else { '' }
    if ($fields[0] -ne 'api.loadout.rip' -or $fields[1] -ne $desiredMap -or
        -not (Test-Path -LiteralPath $settings)) {
        if ((Test-Path -LiteralPath $settings) -and
            -not (Test-Path -LiteralPath ($settings + '.backup-once'))) {
            Copy-Item -LiteralPath $settings -Destination ($settings + '.backup-once')
        }
        $fields[0] = 'api.loadout.rip'
        $fields[1] = $desiredMap
        $content = [string]::Join([Environment]::NewLine, $fields) + [Environment]::NewLine
        [System.IO.File]::WriteAllText($settings, $content, [System.Text.Encoding]::ASCII)
    }
    Write-Host "[OK] Endpoint : api.loadout.rip ; mode : $Mode"

    $steam = Get-Process -Name 'steam' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($steam) {
        if (-not $CloseSteam) {
            throw "Steam est ouvert : ferme-le avec Steam > Quitter, ou utilise -CloseSteam."
        }
        $steamExe = $steam.Path
        if (-not $steamExe -or -not (Test-Path -LiteralPath $steamExe)) {
            throw "Steam est ouvert : ferme-le manuellement via Steam > Quitter."
        }
        Write-Host '[INFO] Fermeture normale de Steam (steam.exe -shutdown)...'
        Start-Process -FilePath $steamExe -ArgumentList '-shutdown' | Out-Null
        for ($i = 0; $i -lt 40; $i++) {
            if (-not (Get-Process -Name 'steam' -ErrorAction SilentlyContinue)) { break }
            Start-Sleep -Milliseconds 500
        }
        if (Get-Process -Name 'steam' -ErrorAction SilentlyContinue) {
            throw "Steam est toujours ouvert. Quitte-le depuis son interface (aucun arret force)."
        }
    }

    Write-Host '[1/2] Ouverture du patcher Loadout Reloaded...'
    $patcherProcess = Start-Process -FilePath $patcher -WorkingDirectory $toolsDir -PassThru
    Start-Sleep -Milliseconds 800
    if ($patcherProcess.HasExited) { throw 'Le patcher a quitte avant de detecter Loadout.' }

    Write-Host '[2/2] Demarrage de Loadout avec le profil SSE deja enregistre...'
    Start-Process -FilePath $launcher -WorkingDirectory $sseDir -ArgumentList '-appid 208090' | Out-Null

    $found = $false
    for ($i = 0; $i -lt 30; $i++) {
        if (Get-Process -Name 'Loadout' -ErrorAction SilentlyContinue) {
            $found = $true
            break
        }
        Start-Sleep -Milliseconds 500
    }

    if ($found) {
        Write-Host '[OK] Loadout.exe detecte. Laisse le patcher appliquer ses changements.'
        Write-Host 'Si la connexion echoue au premier passage, clique UNE fois sur Reessayer.'
        if ($Mode -eq 'BotWave') {
            Write-Host 'BotWave : carte de demarrage drillcavern_botwave (mode experimental).'
            Write-Host "Si le jeu plante, utilise LANCER_LOADOUT.cmd pour restaurer la carte de test."
        } else {
            Write-Host 'Pour jouer : Armurerie > Test ; ou choisis une carte dans le patcher.'
        }
    } else {
        Write-Warning 'Demarrage automatique non confirme. Ouverture de SSELauncher pour lancer Loadout manuellement.'
        Start-Process -FilePath $launcher -WorkingDirectory $sseDir | Out-Null
    }
} catch {
    Write-Host "[ERREUR] $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
