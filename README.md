# Diaporama

*[English version](README.en.md)*

Diaporama plein écran de photos et vidéos, affiché dans le navigateur.
On lui donne le chemin d'un dossier ; un petit serveur local Python sert la page.
Un seul fichier Python, aucune dépendance.

![Le diaporama avec le panneau de réglages ouvert](docs/screenshot.png)

## Installation (Windows)

1. Sur cette page, bouton vert **Code**, puis **Download ZIP**, et décompresser le fichier.
2. Double-cliquer sur **`Install.bat`**.

L'installateur, sans droits administrateur :

- installe Python 3 s'il manque (il demande d'abord) ;
- copie le diaporama dans `%LOCALAPPDATA%\Diaporama` ;
- crée une icône **Diaporama** sur le Bureau, dans le menu Démarrer et dans « Envoyer vers ».

`Install.bat` fonctionne aussi tout seul : s'il ne trouve pas les autres fichiers à côté de lui,
il les télécharge depuis ce dépôt.

Si Windows affiche « Windows a protégé votre ordinateur », cliquer sur
**Informations complémentaires**, puis **Exécuter quand même**.

Pour désinstaller : menu Démarrer, **Désinstaller Diaporama**.

## Lancement

- Double-cliquer sur l'icône **Diaporama** et choisir un dossier.
- Ou glisser un dossier de photos sur l'icône.
- Ou clic droit sur un dossier, **Envoyer vers**, **Diaporama**
  (sous Windows 11, passer d'abord par « Afficher plus d'options »).
- Ou en ligne de commande :

```
py slideshow.py "C:\Users\Moi\Pictures\Vacances"
```

Le navigateur s'ouvre ; un clic sur « Démarrer » lance le plein écran.
Fermer la fenêtre noire arrête le diaporama.

Sur Mac ou Linux : `python3 slideshow.py /chemin/vers/dossier`.

## Options au lancement

| Option | Effet |
| --- | --- |
| `--duree 8` | secondes par photo (défaut : 5) |
| `--ordre nom\|date\|aleatoire` | ordre de défilement |
| `--aleatoire` | raccourci pour `--ordre aleatoire` |
| `--auto` | démarre sans attendre de clic (vidéos muettes) |
| `--reseau` | accessible depuis les autres appareils du réseau local |
| `--port 8000` | port du serveur |
| `--sans-navigateur` | n'ouvre pas le navigateur automatiquement |
| `--langue fr\|en\|es` | langue de l'interface (défaut : automatique) |

Chaque option a aussi un nom anglais : `--duration`, `--order name|date|random`, `--shuffle`,
`--network`, `--no-browser`, `--lang`.

## Réglages dans la page

Roue dentée ou touche `S` : durée par photo, ordre, transition, cadrage, légende,
son et durée maximale des vidéos, sous-dossiers, boucle, langue. Les choix sont mémorisés.

## Langues

L'interface existe en français, en anglais et en espagnol. Par défaut, la page suit la langue
du navigateur et les messages de la console celle de Windows ; une langue non traduite
donne l'anglais. On peut forcer la langue dans les réglages ou avec `--langue`.

Pour ajouter une langue, il suffit de compléter deux dictionnaires dans `slideshow.py` :
`MSG` (console) et `I18N` (page web), puis d'ajouter la langue au sélecteur.
L'installateur reste en français.

## Clavier

| Touche | Action |
| --- | --- |
| `←` `→` | précédent / suivant |
| `Espace` | pause / lecture |
| `F` | plein écran |
| `S` | réglages |

## Formats

- Photos : JPG, PNG, GIF, WebP, BMP, AVIF, SVG
- Vidéos : MP4, M4V, WebM, MOV, OGV (selon ce que le navigateur sait lire)

Les photos HEIC ne sont pas prises en charge. Le tri par date utilise la date de
modification du fichier.
