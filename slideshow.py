#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Diaporama plein écran (photos + vidéos) servi dans le navigateur.

Utilisation :
    py slideshow.py "C:\\Users\\Moi\\Pictures\\Vacances"
    py slideshow.py "D:\\Photos" --duree 8 --aleatoire
    py slideshow.py "D:\\Photos" --reseau        (accessible depuis une télé / tablette)
    py slideshow.py "D:\\Photos" --lang en       (interface en anglais ; fr, en, es)

Aucune dépendance : Python 3.8+ suffit.
"""
import argparse
import json
import os
import socket
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

IMAGES = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp",
    ".avif": "image/avif", ".svg": "image/svg+xml",
}
VIDEOS = {
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm",
    ".mov": "video/quicktime", ".ogv": "video/ogg",
}
TYPES = dict(IMAGES, **VIDEOS)

ROOT = ""       # dossier servi (chemin absolu réel)
CLI = {}        # réglages imposés par la ligne de commande


def scan():
    """Liste récursive des médias : chemin relatif (avec /), type, date de modification."""
    items = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if not d.startswith((".", "$")))
        for name in files:
            ext = os.path.splitext(name)[1].lower()
            if ext not in TYPES or name.startswith("."):
                continue
            full = os.path.join(base, name)
            try:
                mtime = os.path.getmtime(full)
            except OSError:
                continue
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            items.append({"p": rel, "t": "v" if ext in VIDEOS else "i", "m": mtime})
    return items


def resolve(rel):
    """Chemin relatif d'URL -> chemin absolu, seulement s'il reste dans ROOT."""
    parts = [p for p in unquote(rel).split("/") if p]
    if not parts or any(p in (".", "..") or "\\" in p or ":" in p for p in parts):
        return None
    full = os.path.realpath(os.path.join(ROOT, *parts))
    try:
        inside = os.path.commonpath([os.path.normcase(full), os.path.normcase(ROOT)]) == os.path.normcase(ROOT)
    except ValueError:
        inside = False
    if not inside or not os.path.isfile(full):
        return None
    if os.path.splitext(full)[1].lower() not in TYPES:
        return None
    return full


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send_bytes(self, body, ctype, status=200, head=False):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def do_HEAD(self):
        self.route(head=True)

    def do_GET(self):
        self.route(head=False)

    def route(self, head):
        try:
            path = urlsplit(self.path).path
            if path in ("/", "/index.html"):
                cfg = json.dumps(CLI, ensure_ascii=False).replace("</", "<\\/")
                html = PAGE.replace("__CLI__", cfg).encode("utf-8")
                self.send_bytes(html, "text/html; charset=utf-8", head=head)
            elif path == "/api/list":
                body = json.dumps(scan(), ensure_ascii=False).encode("utf-8")
                self.send_bytes(body, "application/json; charset=utf-8", head=head)
            elif path.startswith("/media/"):
                self.send_media(path[len("/media/"):], head)
            else:
                self.send_bytes(b"Introuvable", "text/plain; charset=utf-8", 404, head)
        except (ConnectionError, TimeoutError):
            pass  # le navigateur a coupé (changement de diapo, fermeture d'onglet)

    def send_media(self, rel, head):
        full = resolve(rel)
        if not full:
            return self.send_bytes(b"Introuvable", "text/plain; charset=utf-8", 404, head)
        size = os.path.getsize(full)
        start, end, status = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes=") and size > 0:
            try:
                a, b = rng[6:].split(",")[0].strip().split("-", 1)
                if a == "":
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
                if start > end or start >= size:
                    raise ValueError
                status = 206
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        length = end - start + 1 if size > 0 else 0
        self.send_response(status)
        self.send_header("Content-Type", TYPES[os.path.splitext(full)[1].lower()])
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "private, max-age=3600")
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        if head:
            return
        with open(full, "rb") as f:
            f.seek(start)
            left = length
            while left > 0:
                chunk = f.read(min(256 * 1024, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)


# ---------- Langues de la console et de la ligne de commande ----------
# Pour ajouter une langue : copier un bloc ci-dessous, et faire de même dans I18N (page web).
MSG = {
    "fr": {
        "desc": "Diaporama plein écran de photos et vidéos dans le navigateur.",
        "h_folder": "dossier contenant les photos et vidéos",
        "h_duration": "secondes par photo (défaut : 5)",
        "h_order": "ordre de défilement : nom, date ou aleatoire",
        "h_shuffle": "raccourci pour --ordre aleatoire",
        "h_auto": "démarre sans attendre de clic (vidéos muettes, pas de plein écran automatique)",
        "h_network": "rend le diaporama accessible aux autres appareils du réseau local",
        "h_port": "port (défaut : 8000)",
        "h_nobrowser": "n'ouvre pas le navigateur automatiquement",
        "h_lang": "langue de l'interface : fr, en ou es (défaut : celle du système)",
        "choose": "Choisissez le dossier de photos et vidéos",
        "prompt": "Chemin du dossier de photos/vidéos : ",
        "not_found": "Dossier introuvable : %s",
        "empty": "(vide)",
        "no_port": "Aucun port libre entre %d et %d.",
        "folder": "Dossier  : %s",
        "content": "Contenu  : %d photo(s), %d vidéo(s)",
        "address": "Adresse  : %s",
        "network": "Réseau   : http://%s:%d  (autres appareils du même réseau)",
        "stop": "Ctrl+C pour arrêter.",
        "stopping": "Arrêt.",
    },
    "en": {
        "desc": "Full-screen slideshow of photos and videos in the browser.",
        "h_folder": "folder containing the photos and videos",
        "h_duration": "seconds per photo (default: 5)",
        "h_order": "slide order: name, date or random",
        "h_shuffle": "shortcut for --order random",
        "h_auto": "start without waiting for a click (muted videos, no automatic full screen)",
        "h_network": "make the slideshow reachable from other devices on the local network",
        "h_port": "port (default: 8000)",
        "h_nobrowser": "do not open the browser automatically",
        "h_lang": "interface language: fr, en or es (default: the system's)",
        "choose": "Choose the folder of photos and videos",
        "prompt": "Path to the photo/video folder: ",
        "not_found": "Folder not found: %s",
        "empty": "(empty)",
        "no_port": "No free port between %d and %d.",
        "folder": "Folder   : %s",
        "content": "Content  : %d photo(s), %d video(s)",
        "address": "Address  : %s",
        "network": "Network  : http://%s:%d  (other devices on the same network)",
        "stop": "Press Ctrl+C to stop.",
        "stopping": "Stopped.",
    },
    "es": {
        "desc": "Presentación a pantalla completa de fotos y vídeos en el navegador.",
        "h_folder": "carpeta que contiene las fotos y los vídeos",
        "h_duration": "segundos por foto (predeterminado: 5)",
        "h_order": "orden de las diapositivas: nombre, fecha o aleatorio",
        "h_shuffle": "atajo para --order random",
        "h_auto": "empieza sin esperar un clic (vídeos sin sonido, sin pantalla completa automática)",
        "h_network": "hace la presentación accesible desde otros dispositivos de la red local",
        "h_port": "puerto (predeterminado: 8000)",
        "h_nobrowser": "no abre el navegador automáticamente",
        "h_lang": "idioma de la interfaz: fr, en o es (predeterminado: el del sistema)",
        "choose": "Elija la carpeta de fotos y vídeos",
        "prompt": "Ruta de la carpeta de fotos/vídeos: ",
        "not_found": "Carpeta no encontrada: %s",
        "empty": "(vacía)",
        "no_port": "Ningún puerto libre entre %d y %d.",
        "folder": "Carpeta   : %s",
        "content": "Contenido : %d foto(s), %d vídeo(s)",
        "address": "Dirección : %s",
        "network": "Red       : http://%s:%d  (otros dispositivos de la misma red)",
        "stop": "Pulse Ctrl+C para detener.",
        "stopping": "Detenido.",
    },
}
LANGS = list(MSG)
ORDERS = {  # valeurs acceptées pour --ordre / --order, dans toutes les langues
    "nom": "nom", "name": "nom", "nombre": "nom",
    "date": "date", "fecha": "date",
    "aleatoire": "aleatoire", "aléatoire": "aleatoire", "random": "aleatoire",
    "shuffle": "aleatoire", "aleatorio": "aleatoire",
}
T = MSG["en"]


def system_lang():
    """Langue du système (fr, en, es…), ou en si elle n'est pas traduite."""
    name = ""
    if os.name == "nt":
        try:
            import ctypes
            import locale
            name = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
        except Exception:
            name = ""
    if not name:
        for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
            if os.environ.get(var):
                name = os.environ[var]
                break
    code = name[:2].lower()
    return code if code in MSG else "en"


def lang_from_argv(argv):
    """Lit --langue / --lang avant argparse, pour traduire aussi l'aide."""
    for i, a in enumerate(argv):
        for opt in ("--langue", "--lang"):
            if a == opt and i + 1 < len(argv):
                return argv[i + 1].lower()
            if a.startswith(opt + "="):
                return a.split("=", 1)[1].lower()
    return None


def choose_folder():
    """Fenêtre de choix de dossier. Renvoie le chemin, None si annulé,
    ou "" si aucune fenêtre n'est possible (pas de tkinter, pas d'écran)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except tk.TclError:
            pass
        path = filedialog.askdirectory(title=T["choose"], mustexist=True)
        root.destroy()
        return path or None
    except Exception:
        return ""


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # aucun paquet n'est envoyé
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return None


def main():
    global ROOT, CLI, T
    forced = lang_from_argv(sys.argv[1:])
    lang = forced if forced in MSG else system_lang()
    T = MSG[lang]

    def order(value):
        v = value.lower()
        if v not in ORDERS:
            raise argparse.ArgumentTypeError(", ".join(sorted(ORDERS)))
        return ORDERS[v]

    ap = argparse.ArgumentParser(description=T["desc"])
    ap.add_argument("dossier", nargs="?", metavar="folder", help=T["h_folder"])
    ap.add_argument("--duree", "--duration", dest="duree", type=float, help=T["h_duration"])
    ap.add_argument("--ordre", "--order", dest="ordre", type=order, help=T["h_order"])
    ap.add_argument("--aleatoire", "--shuffle", dest="aleatoire", action="store_true", help=T["h_shuffle"])
    ap.add_argument("--auto", action="store_true", help=T["h_auto"])
    ap.add_argument("--reseau", "--network", dest="reseau", action="store_true", help=T["h_network"])
    ap.add_argument("--port", type=int, default=8000, help=T["h_port"])
    ap.add_argument("--sans-navigateur", "--no-browser", dest="sans_navigateur", action="store_true", help=T["h_nobrowser"])
    ap.add_argument("--langue", "--lang", dest="langue", type=str.lower, choices=LANGS, help=T["h_lang"])
    args = ap.parse_args()

    folder = args.dossier
    if not folder:
        folder = choose_folder()
        if folder is None:          # fenêtre de choix fermée sans choisir
            sys.exit(0)
    if not folder:
        try:
            folder = input(T["prompt"])
        except EOFError:
            folder = ""
    folder = os.path.expanduser(folder.strip().strip('"').strip("'"))
    if not folder or not os.path.isdir(folder):
        print(T["not_found"] % (folder or T["empty"]))
        sys.exit(1)
    ROOT = os.path.realpath(folder)

    CLI = {"dossier": os.path.basename(ROOT.rstrip("\\/")) or ROOT}
    if args.duree:
        CLI["duree"] = max(0.5, args.duree)
    if args.aleatoire:
        CLI["ordre"] = "aleatoire"
    elif args.ordre:
        CLI["ordre"] = args.ordre
    if args.auto:
        CLI["auto"] = True
    if args.langue:
        CLI["langue"] = args.langue   # sinon la page suit la langue du navigateur

    host = "0.0.0.0" if args.reseau else "127.0.0.1"
    server = None
    for port in range(args.port, args.port + 20):
        try:
            server = ThreadingHTTPServer((host, port), Handler)
            break
        except OSError:
            continue
    if not server:
        print(T["no_port"] % (args.port, args.port + 19))
        sys.exit(1)
    server.daemon_threads = True

    items = scan()
    n_img = sum(1 for i in items if i["t"] == "i")
    url = "http://localhost:%d" % port
    print(T["folder"] % ROOT)
    print(T["content"] % (n_img, len(items) - n_img))
    print(T["address"] % url)
    if args.reseau:
        ip = lan_ip()
        if ip:
            print(T["network"] % (ip, port))
    print(T["stop"])

    if not args.sans_navigateur:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n" + T["stopping"])
        server.server_close()


PAGE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Diaporama</title>
<style>
  :root { --fit: contain; --accent: #e8b04a; }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; background: #000; color: #f2f2f2; overflow: hidden;
    font: 15px/1.4 "Segoe UI", system-ui, sans-serif; }
  body.idle { cursor: none; }
  #stage { position: fixed; inset: 0; overflow: hidden; background: #000; }
  .slide { position: absolute; inset: 0; will-change: opacity, transform; }
  .slide img, .slide video { width: 100%; height: 100%; object-fit: var(--fit); display: block; }

  #caption { position: fixed; left: 28px; bottom: 24px; max-width: 70vw; padding: 6px 12px;
    background: rgba(0,0,0,.45); border-radius: 6px; font-size: 17px; text-shadow: 0 1px 2px #000;
    transition: bottom .25s; pointer-events: none; }
  #caption:empty { display: none; }
  body:not(.idle) #caption { bottom: 84px; }

  #bar { position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%); display: flex; align-items: center;
    gap: 4px; padding: 6px 10px; background: rgba(20,20,20,.82); border: 1px solid rgba(255,255,255,.12);
    border-radius: 12px; backdrop-filter: blur(8px); transition: opacity .25s; }
  body.idle #bar { opacity: 0; pointer-events: none; }
  #bar button { width: 42px; height: 42px; border: 0; border-radius: 8px; background: none; color: inherit;
    font-size: 19px; cursor: pointer; }
  #bar button:hover { background: rgba(255,255,255,.14); }
  #counter { min-width: 86px; text-align: center; font-variant-numeric: tabular-nums; opacity: .8; }

  #panel { position: fixed; top: 0; right: 0; bottom: 0; width: 330px; max-width: 100vw; padding: 22px 22px 30px;
    background: rgba(18,18,18,.94); border-left: 1px solid rgba(255,255,255,.12); overflow-y: auto;
    transform: translateX(100%); transition: transform .25s; }
  #panel.open { transform: none; }
  #panel h2 { margin: 0 0 16px; font-size: 18px; font-weight: 600; }
  #panel label { display: block; margin: 14px 0 5px; opacity: .75; font-size: 13px; }
  #panel label.check { display: flex; align-items: center; gap: 9px; opacity: 1; font-size: 15px; cursor: pointer; }
  #panel select, #panel input[type=number] { width: 100%; padding: 8px 10px; border-radius: 7px; font: inherit;
    border: 1px solid rgba(255,255,255,.2); background: #262626; color: inherit; }
  #panel input[type=range] { width: 100%; accent-color: var(--accent); }
  #panel input[type=checkbox] { width: 17px; height: 17px; accent-color: var(--accent); }
  #panel .val { float: right; opacity: 1; color: var(--accent); }
  #panel .keys { margin-top: 24px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,.12);
    font-size: 13px; opacity: .65; line-height: 1.8; }
  kbd { padding: 1px 6px; border: 1px solid rgba(255,255,255,.3); border-radius: 4px; font: inherit; }
  #close { position: absolute; top: 14px; right: 14px; width: 34px; height: 34px; border: 0; border-radius: 7px;
    background: none; color: inherit; font-size: 18px; cursor: pointer; }
  #close:hover { background: rgba(255,255,255,.14); }

  #start, #msg { position: fixed; inset: 0; display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 14px; text-align: center; padding: 24px; }
  #start { background: #0b0b0b; cursor: pointer; }
  #start h1 { margin: 0; font-size: clamp(26px, 5vw, 52px); font-weight: 600; }
  #start p { margin: 0; opacity: .65; }
  #start button { margin-top: 18px; padding: 14px 38px; border: 0; border-radius: 10px; background: var(--accent);
    color: #1a1200; font: inherit; font-size: 19px; font-weight: 600; cursor: pointer; }
  #msg { pointer-events: none; font-size: 20px; opacity: .8; }
  [hidden] { display: none !important; }
</style>
</head>
<body>
<div id="stage"></div>
<div id="msg" hidden></div>
<div id="caption"></div>

<div id="bar">
  <button id="bPrev" data-i18n-title="prev">&#9664;</button>
  <button id="bPlay" data-i18n-title="play">&#10074;&#10074;</button>
  <button id="bNext" data-i18n-title="next">&#9654;</button>
  <span id="counter">–</span>
  <button id="bFull" data-i18n-title="full">&#9974;</button>
  <button id="bSet" data-i18n-title="settings">&#9881;</button>
</div>

<aside id="panel">
  <button id="close" data-i18n-title="close">&#10005;</button>
  <h2 data-i18n="settingsTitle"></h2>

  <label><span data-i18n="duration"></span> <span class="val" id="vDuree"></span></label>
  <input type="range" id="duree" min="1" max="60" step="1">

  <label data-i18n="order"></label>
  <select id="ordre">
    <option value="nom" data-i18n="orderName"></option>
    <option value="date" data-i18n="orderDate"></option>
    <option value="aleatoire" data-i18n="orderRandom"></option>
  </select>

  <label data-i18n="transition"></label>
  <select id="transition">
    <option value="fondu" data-i18n="trFade"></option>
    <option value="glissement" data-i18n="trSlide"></option>
    <option value="aucune" data-i18n="trNone"></option>
  </select>

  <label><span data-i18n="trDuration"></span> <span class="val" id="vTrans"></span></label>
  <input type="range" id="dureeTransition" min="0.2" max="3" step="0.1">

  <label data-i18n="fit"></label>
  <select id="cadrage">
    <option value="contain" data-i18n="fitContain"></option>
    <option value="cover" data-i18n="fitCover"></option>
  </select>

  <label data-i18n="caption"></label>
  <select id="legende">
    <option value="aucune" data-i18n="capNone"></option>
    <option value="nom" data-i18n="capName"></option>
    <option value="date" data-i18n="capDate"></option>
    <option value="les-deux" data-i18n="capBoth"></option>
  </select>

  <label data-i18n="maxVideo"></label>
  <input type="number" id="maxVideo" min="0" step="1">

  <label class="check" style="margin-top:18px"><input type="checkbox" id="son"> <span data-i18n="sound"></span></label>
  <label class="check"><input type="checkbox" id="sousDossiers"> <span data-i18n="subfolders"></span></label>
  <label class="check"><input type="checkbox" id="boucle"> <span data-i18n="loop"></span></label>

  <label>Langue · Language · Idioma</label>
  <select id="langue">
    <option value="auto" data-i18n="langAuto"></option>
    <option value="fr">Français</option>
    <option value="en">English</option>
    <option value="es">Español</option>
  </select>

  <div class="keys" data-i18n-html="keys"></div>
</aside>

<div id="start">
  <h1 id="sTitle"></h1>
  <p id="sCount"></p>
  <button id="sGo" data-i18n="start"></button>
  <p data-i18n="startHint"></p>
</div>

<script>
const CLI = __CLI__;

/* ---------- langues ----------
   Pour ajouter une langue : copier un bloc, le traduire, puis ajouter
   une <option> dans le sélecteur « langue » (et un bloc dans MSG côté Python). */
const I18N = {
  fr: {
    appName: 'Diaporama',
    prev: 'Précédent (←)', play: 'Pause / lecture (Espace)', next: 'Suivant (→)',
    full: 'Plein écran (F)', settings: 'Réglages (S)', close: 'Fermer',
    settingsTitle: 'Réglages', duration: 'Durée par photo',
    order: 'Ordre', orderName: 'Par nom', orderDate: "Par date (plus ancien d'abord)", orderRandom: 'Aléatoire',
    transition: 'Transition', trFade: 'Fondu', trSlide: 'Glissement', trNone: 'Aucune',
    trDuration: 'Durée de la transition',
    fit: 'Cadrage', fitContain: 'Image entière (bandes noires)', fitCover: "Remplir l'écran (recadré)",
    caption: 'Légende', capNone: 'Aucune', capName: 'Nom du fichier', capDate: 'Date', capBoth: 'Nom et date',
    maxVideo: 'Durée maximale des vidéos, en secondes (0 = en entier)',
    sound: 'Son des vidéos', subfolders: 'Inclure les sous-dossiers', loop: 'Recommencer à la fin',
    langAuto: 'Automatique (navigateur)',
    keys: '<kbd>←</kbd> <kbd>→</kbd> précédent / suivant<br><kbd>Espace</kbd> pause &nbsp; <kbd>F</kbd> plein écran<br><kbd>S</kbd> réglages &nbsp; <kbd>Échap</kbd> quitter le plein écran',
    start: 'Démarrer', startHint: "Cliquez n'importe où ou appuyez sur Entrée", loading: 'Chargement…',
    photo: { one: 'photo', other: 'photos' }, video: { one: 'vidéo', other: 'vidéos' },
    nothing: 'Aucune photo ou vidéo trouvée', nothingHere: 'Aucune photo ou vidéo trouvée dans ce dossier.',
    unreadable: 'Aucun fichier lisible par ce navigateur.',
  },
  en: {
    appName: 'Slideshow',
    prev: 'Previous (←)', play: 'Pause / play (Space)', next: 'Next (→)',
    full: 'Full screen (F)', settings: 'Settings (S)', close: 'Close',
    settingsTitle: 'Settings', duration: 'Time per photo',
    order: 'Order', orderName: 'By name', orderDate: 'By date (oldest first)', orderRandom: 'Random',
    transition: 'Transition', trFade: 'Fade', trSlide: 'Slide', trNone: 'None',
    trDuration: 'Transition length',
    fit: 'Framing', fitContain: 'Whole image (black bars)', fitCover: 'Fill the screen (cropped)',
    caption: 'Caption', capNone: 'None', capName: 'File name', capDate: 'Date', capBoth: 'Name and date',
    maxVideo: 'Maximum video length, in seconds (0 = play in full)',
    sound: 'Video sound', subfolders: 'Include subfolders', loop: 'Start over at the end',
    langAuto: 'Automatic (browser)',
    keys: '<kbd>←</kbd> <kbd>→</kbd> previous / next<br><kbd>Space</kbd> pause &nbsp; <kbd>F</kbd> full screen<br><kbd>S</kbd> settings &nbsp; <kbd>Esc</kbd> exit full screen',
    start: 'Start', startHint: 'Click anywhere or press Enter', loading: 'Loading…',
    photo: { one: 'photo', other: 'photos' }, video: { one: 'video', other: 'videos' },
    nothing: 'No photos or videos found', nothingHere: 'No photos or videos found in this folder.',
    unreadable: 'No file this browser can play.',
  },
  es: {
    appName: 'Presentación',
    prev: 'Anterior (←)', play: 'Pausa / reproducir (Espacio)', next: 'Siguiente (→)',
    full: 'Pantalla completa (F)', settings: 'Ajustes (S)', close: 'Cerrar',
    settingsTitle: 'Ajustes', duration: 'Tiempo por foto',
    order: 'Orden', orderName: 'Por nombre', orderDate: 'Por fecha (más antigua primero)', orderRandom: 'Aleatorio',
    transition: 'Transición', trFade: 'Fundido', trSlide: 'Deslizamiento', trNone: 'Ninguna',
    trDuration: 'Duración de la transición',
    fit: 'Encuadre', fitContain: 'Imagen completa (bandas negras)', fitCover: 'Llenar la pantalla (recortada)',
    caption: 'Leyenda', capNone: 'Ninguna', capName: 'Nombre del archivo', capDate: 'Fecha', capBoth: 'Nombre y fecha',
    maxVideo: 'Duración máxima de los vídeos, en segundos (0 = completos)',
    sound: 'Sonido de los vídeos', subfolders: 'Incluir subcarpetas', loop: 'Volver a empezar al final',
    langAuto: 'Automático (navegador)',
    keys: '<kbd>←</kbd> <kbd>→</kbd> anterior / siguiente<br><kbd>Espacio</kbd> pausa &nbsp; <kbd>F</kbd> pantalla completa<br><kbd>S</kbd> ajustes &nbsp; <kbd>Esc</kbd> salir de pantalla completa',
    start: 'Empezar', startHint: 'Haga clic en cualquier lugar o pulse Intro', loading: 'Cargando…',
    photo: { one: 'foto', other: 'fotos' }, video: { one: 'vídeo', other: 'vídeos' },
    nothing: 'No se encontraron fotos ni vídeos', nothingHere: 'No se encontraron fotos ni vídeos en esta carpeta.',
    unreadable: 'Ningún archivo que este navegador pueda reproducir.',
  },
};
let LANG = 'fr', LOCALE = 'fr', msgKey = '';
function t(key) { return (I18N[LANG] && I18N[LANG][key]) || I18N.en[key] || key; }
function plural(n, key) {
  let form = 'other';
  try { form = new Intl.PluralRules(LOCALE).select(n); } catch (e) {}
  const forms = t(key);
  return n + ' ' + (forms[form] || forms.other);
}
function resolveLang() {
  const wanted = cfg.langue && cfg.langue !== 'auto' ? [cfg.langue] : (navigator.languages || [navigator.language]);
  for (const tag of wanted) {
    const code = String(tag || '').slice(0, 2).toLowerCase();
    if (I18N[code]) return [code, cfg.langue === 'auto' ? tag : code];
  }
  return ['en', 'en'];
}
function applyLang() {
  [LANG, LOCALE] = resolveLang();
  document.documentElement.lang = LANG;
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-html]').forEach(el => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll('[data-i18n-title]').forEach(el => { el.title = t(el.dataset.i18nTitle); });
  $('sTitle').textContent = CLI.dossier || t('appName');
  document.title = (CLI.dossier ? CLI.dossier + ' – ' : '') + t('appName');
  if (msgKey) message(msgKey);
}
const DEF = { duree: 5, ordre: 'nom', transition: 'fondu', dureeTransition: 1, cadrage: 'contain',
              legende: 'aucune', maxVideo: 0, son: false, sousDossiers: true, boucle: true, langue: 'auto' };
const KEY = 'diaporama-reglages';
const $ = id => document.getElementById(id);

function loadSaved() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
function save() {
  const out = {}; for (const k in DEF) out[k] = cfg[k];
  try { localStorage.setItem(KEY, JSON.stringify(out)); } catch (e) {}
}
const cfg = Object.assign({}, DEF, loadSaved());
for (const k in DEF) if (k in CLI) cfg[k] = CLI[k];   // la ligne de commande a priorité

const stage = $('stage');
let all = [], list = [], idx = 0;
let token = 0, timer = null, paused = false, started = false, loaded = false;
let current = null, pending = null, lastDir = 1, errors = 0;

/* ---------- liste ---------- */
async function refresh() {
  try { all = await (await fetch('/api/list', { cache: 'no-store' })).json(); } catch (e) {}
}
function buildList(keepPath) {
  list = all.filter(it => cfg.sousDossiers || !it.p.includes('/'));
  if (cfg.ordre === 'date') list.sort((a, b) => a.m - b.m);
  else if (cfg.ordre === 'aleatoire') {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1)); [list[i], list[j]] = [list[j], list[i]];
    }
  } else list.sort((a, b) => a.p.localeCompare(b.p, 'fr', { numeric: true, sensitivity: 'base' }));
  if (keepPath) {
    const i = list.findIndex(it => it.p === keepPath);
    if (i > 0 && cfg.ordre === 'aleatoire') { [list[0], list[i]] = [list[i], list[0]]; idx = 0; }
    else idx = Math.max(0, i);
  }
}
const urlOf = it => '/media/' + it.p.split('/').map(encodeURIComponent).join('/');

/* ---------- défilement ---------- */
function message(key) { msgKey = key || ''; $('msg').textContent = msgKey ? t(msgKey) : ''; $('msg').hidden = !msgKey; }

function dropVideo(v) { if (v) { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {} } }

async function advance(dir) {
  lastDir = dir;
  clearTimeout(timer);
  let n = idx + dir;
  if (n >= list.length) {
    if (!cfg.boucle && list.length) { setPaused(true); return; }
    await refresh(); buildList(null); n = 0;       // reprend les fichiers ajoutés entre-temps
  } else if (n < 0) n = list.length - 1;
  idx = n;
  show();
}

function show() {
  clearTimeout(timer);
  const my = ++token;
  if (pending) { dropVideo(pending); pending = null; }
  const it = list[idx];
  if (!it) {
    message('nothingHere');
    if (current) { current.remove(); current = null; }
    updateInfo();
    timer = setTimeout(async () => { await refresh(); buildList(null); idx = 0; show(); }, 5000);
    return;
  }
  const slide = document.createElement('div');
  slide.className = 'slide';
  const fail = () => {
    if (my !== token) return;
    if (++errors >= list.length) { message('unreadable'); return; }
    advance(lastDir);
  };
  if (it.t === 'v') {
    const v = document.createElement('video');
    pending = v;
    v.muted = !cfg.son; v.playsInline = true; v.preload = 'auto';
    v.addEventListener('loadeddata', () => {
      if (my !== token) return;
      pending = null;
      enter(slide, it);
      if (!paused) playVideo(v);
      if (cfg.maxVideo > 0 && !paused) timer = setTimeout(() => advance(1), cfg.maxVideo * 1000);
    }, { once: true });
    v.addEventListener('ended', () => { if (my === token) advance(1); });
    v.addEventListener('error', fail);
    v.src = urlOf(it);
    slide.appendChild(v);
  } else {
    const img = new Image();
    img.onload = () => { if (my !== token) return; enter(slide, it); arm(); };
    img.onerror = fail;
    img.src = urlOf(it);
    slide.appendChild(img);
  }
}

function playVideo(v) {
  const p = v.play();
  if (p) p.catch(() => { v.muted = true; v.play().catch(() => {}); });   // son bloqué -> muet
}

function arm() {
  clearTimeout(timer);
  if (!paused) timer = setTimeout(() => advance(1), cfg.duree * 1000);
}

function enter(slide, it) {
  errors = 0; message('');
  const old = current; current = slide; slide.item = it;
  const kind = old ? cfg.transition : 'aucune';
  const T = kind === 'aucune' ? 0 : cfg.dureeTransition * 1000;
  const tr = 'opacity ' + T + 'ms ease, transform ' + T + 'ms ease';
  if (kind === 'fondu') slide.style.opacity = 0;
  if (kind === 'glissement') slide.style.transform = 'translateX(' + (lastDir * 100) + '%)';
  stage.appendChild(slide);
  void slide.offsetWidth;
  slide.style.transition = tr; slide.style.opacity = 1; slide.style.transform = 'none';
  if (old) {
    const ov = old.querySelector('video'); if (ov) ov.muted = true;
    old.style.transition = tr;
    if (kind === 'fondu') old.style.opacity = 0;
    if (kind === 'glissement') old.style.transform = 'translateX(' + (-lastDir * 100) + '%)';
    setTimeout(() => { dropVideo(ov); old.remove(); }, T + 60);
  }
  updateInfo();
  const next = list[(idx + 1) % list.length];           // précharge la photo suivante
  if (next && next.t === 'i') { new Image().src = urlOf(next); }
}

function updateInfo() {
  $('counter').textContent = list.length ? (idx + 1) + ' / ' + list.length : '0';
  const it = current && current.item;
  let text = '';
  if (it && cfg.legende !== 'aucune') {
    const name = it.p.split('/').pop().replace(/\.[^.]+$/, '');
    const date = new Date(it.m * 1000).toLocaleDateString(LOCALE, { year: 'numeric', month: 'long', day: 'numeric' });
    text = cfg.legende === 'nom' ? name : cfg.legende === 'date' ? date : name + ' · ' + date;
  }
  $('caption').textContent = text;
}

function setPaused(p) {
  paused = p;
  $('bPlay').innerHTML = p ? '&#9654;' : '&#10074;&#10074;';
  const v = current && current.querySelector('video');
  if (p) { clearTimeout(timer); if (v) v.pause(); }
  else if (v) { if (v.ended) advance(1); else playVideo(v); }
  else if (current) {
    if (!cfg.boucle && idx >= list.length - 1) { idx = -1; advance(1); } else arm();
  }
}

/* ---------- plein écran ---------- */
function toggleFull() {
  const d = document, el = d.documentElement;
  if (d.fullscreenElement || d.webkitFullscreenElement) (d.exitFullscreen || d.webkitExitFullscreen).call(d);
  else { const r = el.requestFullscreen || el.webkitRequestFullscreen; if (r) { const p = r.call(el); if (p && p.catch) p.catch(() => {}); } }
}

/* ---------- réglages ---------- */
const FIELDS = ['duree', 'ordre', 'transition', 'dureeTransition', 'cadrage', 'legende', 'maxVideo', 'son', 'sousDossiers', 'boucle', 'langue'];
function paintPanel() {
  for (const k of FIELDS) { const el = $(k); if (el.type === 'checkbox') el.checked = !!cfg[k]; else el.value = cfg[k]; }
  $('vDuree').textContent = cfg.duree + ' s';
  $('vTrans').textContent = Number(cfg.dureeTransition).toFixed(1) + ' s';
  document.documentElement.style.setProperty('--fit', cfg.cadrage);
}
function onChange(k) {
  const el = $(k);
  cfg[k] = el.type === 'checkbox' ? el.checked : (el.type === 'range' || el.type === 'number') ? Math.max(0, Number(el.value) || 0) : el.value;
  save(); paintPanel();
  if (k === 'langue') { applyLang(); updateInfo(); if (!started && loaded) paintStart(); return; }
  if (!started) { if (k === 'sousDossiers') { buildList(null); paintStart(); } return; }
  const v = current && current.querySelector('video');
  if (k === 'ordre' || k === 'sousDossiers') {
    const keep = current && current.item ? current.item.p : null;
    buildList(keep);
    if (keep && list[idx] && list[idx].p === keep) updateInfo(); else { idx = 0; show(); }
  } else if (k === 'duree') { if (!v && current) arm(); }
  else if (k === 'son') { if (v) v.muted = !cfg.son; }
  else if (k === 'maxVideo') {
    if (v && !paused) { clearTimeout(timer); if (cfg.maxVideo > 0) timer = setTimeout(() => advance(1), cfg.maxVideo * 1000); }
  } else if (k === 'legende') updateInfo();
}
for (const k of FIELDS) $(k).addEventListener('input', () => onChange(k));
const panel = $('panel');
function togglePanel(force) { panel.classList.toggle('open', force); wake(); }

/* ---------- commandes ---------- */
let idleTimer = null;
function wake() {
  document.body.classList.remove('idle');
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => { if (!panel.classList.contains('open')) document.body.classList.add('idle'); }, 3000);
}
['mousemove', 'mousedown', 'touchstart'].forEach(e => addEventListener(e, wake, { passive: true }));

$('bPrev').onclick = () => advance(-1);
$('bNext').onclick = () => advance(1);
$('bPlay').onclick = () => setPaused(!paused);
$('bFull').onclick = toggleFull;
$('bSet').onclick = () => togglePanel();
$('close').onclick = () => togglePanel(false);
stage.addEventListener('dblclick', toggleFull);
stage.addEventListener('click', () => { if (panel.classList.contains('open')) togglePanel(false); });

addEventListener('keydown', e => {
  if (e.target.matches('input[type=number], select')) return;
  if (!started) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); begin(true); } return; }
  const k = e.key;
  if (k === 'ArrowRight' || k === 'PageDown') advance(1);
  else if (k === 'ArrowLeft' || k === 'PageUp') advance(-1);
  else if (k === ' ') { e.preventDefault(); setPaused(!paused); }
  else if (k === 'f' || k === 'F') toggleFull();
  else if (k === 's' || k === 'S') togglePanel();
  else if (k === 'Escape') togglePanel(false);
  else return;
  wake();
});

/* ---------- démarrage ---------- */
function paintStart() {
  const ni = list.filter(i => i.t === 'i').length, nv = list.length - ni;
  $('sCount').textContent = list.length ? plural(ni, 'photo') + ', ' + plural(nv, 'video') : t('nothing');
}
function begin(full) {
  if (started) return;
  started = true;
  $('start').hidden = true;
  if (full) toggleFull();
  idx = 0; show(); wake();
}
$('start').addEventListener('click', () => begin(true));

(async function init() {
  applyLang();
  $('sCount').textContent = t('loading');
  paintPanel();
  await refresh(); buildList(null); loaded = true; paintStart();
  if (CLI.auto || new URLSearchParams(location.search).has('auto')) begin(false);
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
