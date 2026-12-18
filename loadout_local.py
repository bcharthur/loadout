# -*- coding: utf-8 -*-
"""Windows / Python 3.9+. Démarrage local de l'API V1 et de la bêta Steam.
Aucune modification de Steam, du jeu, du DNS ou du pare-feu.
Le client Steam garde ses propres réglages. Aucune simulation de partie.
"""
import argparse
import errno
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

HOST, PORT = "127.0.0.1", 9880
APP = "238590"


def read_endpoint(route):
    connection = http.client.HTTPConnection(HOST, PORT, timeout=4)
    stage = "connexion"
    print(f"  GET {route}", flush=True)
    try:
        connection.connect()
        stage = "envoi HTTP"
        connection.request("GET", route)
        stage = "réponse HTTP"
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"{route} a renvoyé HTTP {response.status}.")
        data = json.loads(response.read(65536))
        if not isinstance(data, dict):
            raise RuntimeError(f"Réponse inattendue pour {route}.")
        return data
    except (TimeoutError, socket.timeout) as exc:
        raise TimeoutError(f"Délai de 4 s dépassé à l’étape « {stage} » sur {HOST}:{PORT}{route}.") from exc
    except (ValueError, http.client.HTTPException) as exc:
        raise RuntimeError(f"Réponse HTTP/JSON invalide sur {route} ({type(exc).__name__}).") from exc
    finally:
        connection.close()


def verify_api():
    info = read_endpoint("/GameClient/Info").get("ServiceInfo")
    title = read_endpoint("/GameClient/GetTitleData").get("Data")
    if not isinstance(info, dict) or info.get("ServiceName") != "UberNet":
        raise RuntimeError("Service inattendu sur 9880. Une réponse vide ne valide pas l'API.")
    if not isinstance(title, dict) or not str(title.get("CurrentBuild", "")).isdigit():
        raise RuntimeError("Aucune version de jeu annoncée par l'API.")
    return str(title["CurrentBuild"])


def port_busy():
    # Un essai de réservation sans écoute évite le délai de refus TCP sous Windows.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind((HOST, PORT))
            return False
        except OSError as exc:
            if (exc.errno in (errno.EADDRINUSE, errno.EACCES)
                    or getattr(exc, "winerror", None) in (10048, 10013)):
                return True
            raise RuntimeError(f"Impossible de vérifier le port {PORT} ({exc}).") from exc


def node_path(root):
    def version(path):
        return tuple(int(k) for k in re.findall(r"\d+", path.parent.name)[:3])
    paths = list((root / "tools").glob("node-v*-win-x64/node.exe"))
    if paths:
        return str(max(paths, key=version))
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node introuvable dans le dossier tools ou dans le PATH.")
    return node


def start_api(root):
    directory = root / "api-test"
    js = directory / "loadout.js"
    source = js.read_text(encoding="utf-8-sig")
    # Seule la copie locale déjà configurée par l'utilisateur doit être démarrée.
    calls = re.findall(r'(?m)^\s*app\.listen\((.*)$', source)
    if len(calls) != 1 or not re.match(r"""9880\s*,\s*['"]127\.0\.0\.1['"]\s*[,)]""", calls[0]):
        raise RuntimeError("Vérifie la copie api-test. L'écoute locale sur 127.0.0.1:9880 est requise.")
    for name in ("express", "body-parser"):
        if not (directory / "node_modules" / name / "package.json").is_file():
            raise RuntimeError(f"Module manquant dans api-test : {name}.")
    node = node_path(root)
    subprocess.run([node, "--check", str(js)], cwd=directory, check=True, timeout=15)
    # L'API peut journaliser des en-têtes HTTP. Ne pas les conserver.
    return subprocess.Popen([node, str(js)], cwd=directory, stdout=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL)


def wait_ready(child):
    end = time.monotonic() + 20
    last_error = "Le port reste libre."
    while time.monotonic() < end:
        if child is not None and child.poll() is not None:
            raise RuntimeError(f"Node s'est arrêté (code {child.returncode}).")
        if child is None or port_busy():
            try:
                return verify_api()
            except (OSError, socket.timeout) as exc:
                last_error = str(exc)
                print(f"  API en attente sur {HOST}:{PORT} — {last_error}", flush=True)
                time.sleep(0.6)
        else:
            time.sleep(0.2)
    hint = ("Le port est occupé ou réservé. Si tu as lancé Node dans un autre "
            "terminal, arrête-le avec Ctrl+C dans celui-ci puis réessaie."
            if child is None else "Node a démarré mais ne répond pas correctement.")
    raise RuntimeError(f"{hint} Dernier diagnostic sur {HOST}:{PORT} — {last_error}")


def game_build(steam):
    apps = steam / "steamapps"
    manifest = (apps / f"appmanifest_{APP}.acf").read_text(encoding="utf-8-sig")
    values = dict(re.findall(r'"([^"]+)"\s*"([^"]*)"', manifest))
    if values.get("appid") != APP or values.get("installdir") != "Loadout Beta":
        raise RuntimeError("La bibliothèque Steam sélectionnée ne correspond pas à la bêta.")
    if not (apps / "common" / "Loadout Beta" / "Loadout.exe").is_file():
        raise RuntimeError("Exécutable de la bêta absent de la bibliothèque Steam.")
    return values.get("buildid", "inconnu")


def read_tail(path):
    try:
        with path.open("rb") as f:
            f.seek(max(f.seek(0, 2) - 131072, 0))
            return f.read().replace(b"\x00", b"")
    except (FileNotFoundError, PermissionError):
        return b""


def launch_steam(steam, child):
    if sys.platform != "win32":
        raise RuntimeError("Le lancement du jeu requiert Windows et Steam.")
    print("Build Steam de la bêta :", game_build(steam))
    logfile = Path(os.environ["LOCALAPPDATA"]) / "EdgeOfReality/Loadout/CrashReports/game_log.txt"
    old = read_tail(logfile)
    os.startfile(f"steam://rungameid/{APP}")
    print("Lancement demandé à Steam. Lecture des nouveaux événements pendant 60 s.")
    end = time.monotonic() + 60
    visible = False
    while time.monotonic() < end:
        if child and child.poll() is not None:
            raise RuntimeError("Le serveur local s'est arrêté.")
        current = read_tail(logfile)
        if current and current != old:
            delta = current[len(old):] if current.startswith(old) else current
            old = current
            if not visible and b"Boot.Title" in delta:
                print("Le journal du jeu indique le passage à l'écran titre.")
                visible = True
            if b"->(Log In.Error)" in delta:
                print("Échec de connexion dans le journal du jeu. Aucune partie confirmée.")
                return 2
        time.sleep(0.5)
    print("Aucune entrée en partie vérifiée. Le journal peut être incomplet.")
    return 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--racine", type=Path, default=Path(r"D:\Loadout"))
    parser.add_argument("--steam", type=Path, default=Path(r"D:\Steam"))
    parser.add_argument("--test-api", action="store_true", help="Tester l'API seule puis quitter")
    args = parser.parse_args()
    child = None
    try:
        print(f"Loadout local v2 | Vérification de {HOST}:{PORT}", flush=True)
        if port_busy():
            print("Port occupé ou réservé. Vérification du service existant…", flush=True)
            build = wait_ready(None)
            print("API déjà active. Le processus existant sera conservé.")
        else:
            print("Port libre. Démarrage de Node…", flush=True)
            child = start_api(args.racine.resolve())
            build = wait_ready(child)
            print("API V1 lancée sur 127.0.0.1:9880.")
        print("Info et GetTitleData validés. CurrentBuild annoncé :", build)
        print("Cette API ne démarre pas le serveur de partie. Aucune redirection du client.")
        if args.test_api:
            return 0
        result = launch_steam(args.steam, child)
        if child and result != 2:
            try:
                input("Entrée pour arrêter uniquement l'API lancée ici et quitter. ")
            except EOFError:
                pass
        return result
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=4)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            print("API lancée par ce script arrêtée.")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, ValueError, http.client.HTTPException, subprocess.SubprocessError) as err:
        print(f"Échec du lancement : {err}", file=sys.stderr)
        sys.exit(1)
