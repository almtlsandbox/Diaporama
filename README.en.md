# Diaporama

*[Version française](README.md)*

Full-screen slideshow of photos and videos, shown in the browser.
Give it a folder path; a small local Python server serves the page.
One Python file, no dependencies.

![The slideshow with the settings panel open](docs/screenshot.png)

## Installation (Windows)

1. On this page, click the green **Code** button, then **Download ZIP**, and unzip it.
2. Double-click **`Install.bat`**.

The installer needs no administrator rights. It:

- installs Python 3 if it is missing (it asks first);
- copies the slideshow to `%LOCALAPPDATA%\Diaporama`;
- creates a **Diaporama** icon on the desktop, in the Start menu and in "Send to".

`Install.bat` also works on its own: if the other files are not next to it, it downloads
them from this repository.

If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**.

To uninstall: Start menu, **Désinstaller Diaporama**.

The installer's messages are in French.

## Starting a slideshow

- Double-click the **Diaporama** icon and pick a folder.
- Or drag a photo folder onto the icon.
- Or right-click a folder, **Send to**, **Diaporama**
  (on Windows 11, open "Show more options" first).
- Or from the command line:

```
py slideshow.py "C:\Users\Me\Pictures\Holidays"
```

The browser opens; click "Start" to go full screen.
Closing the black console window stops the slideshow.

On Mac or Linux: `python3 slideshow.py /path/to/folder`.

## Command-line options

| Option | Effect |
| --- | --- |
| `--duration 8` | seconds per photo (default: 5) |
| `--order name\|date\|random` | slide order |
| `--shuffle` | shortcut for `--order random` |
| `--auto` | start without waiting for a click (muted videos) |
| `--network` | reachable from other devices on the local network |
| `--port 8000` | server port |
| `--no-browser` | do not open the browser automatically |
| `--lang fr\|en\|es` | interface language (default: automatic) |

Each option also has a French name: `--duree`, `--ordre nom|date|aleatoire`, `--aleatoire`,
`--reseau`, `--sans-navigateur`, `--langue`.

## Settings in the page

Gear button or the `S` key: time per photo, order, transition, framing, caption,
video sound and maximum length, subfolders, looping, language. Choices are remembered.

## Languages

The interface is available in French, English and Spanish. By default the page follows the
browser's language and the console messages follow Windows'; an untranslated language falls
back to English. You can force a language in the settings or with `--lang`.

To add a language, fill in two dictionaries in `slideshow.py`: `MSG` (console) and `I18N`
(web page), then add the language to the selector.

## Keyboard

| Key | Action |
| --- | --- |
| `←` `→` | previous / next |
| `Space` | pause / play |
| `F` | full screen |
| `S` | settings |

## Formats

- Photos: JPG, PNG, GIF, WebP, BMP, AVIF, SVG
- Videos: MP4, M4V, WebM, MOV, OGV (depending on what the browser can play)

HEIC photos are not supported. Sorting by date uses the file's modification date.
