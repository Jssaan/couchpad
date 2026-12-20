# Couchpad

**Control your Windows PC from your phone, over your home Wi‑Fi.**
Live screen with tap-to-click, touchpad and keyboard, power controls with a
cancel window, media keys, apps, processes and system resources — all from
the phone's browser, no app to install.

[Leer en español](README.es.md)

> The interface is currently in Spanish. English is on the roadmap.

## Features

- **Remote control** — live view of your screen, full phone width. Tap the
  image to click right there, long-press for right click, pinch to zoom (the
  view follows the mouse pointer). Touchpad with scroll strip, special keys
  and live typing.
- **Power** — shut down, restart, sleep, lock, or schedule them. Every action
  waits 15 s and shows a notification on the PC with a **Cancel** button.
- **Media** — what's playing (Spotify, YouTube, VLC…), play/pause/next and volume.
- **Open apps** — visible windows grouped by app, with CPU/RAM, close button.
- **Resources** — CPU, RAM, disk, battery, network.
- **Processes** — sortable list; system processes are protected.
- **Screenshot** — capture any monitor on demand.
- **Activity** — optional log of apps opened/closed (process names only, never keystrokes).

## Install

1. Download **`Couchpad-Setup-x.y.z.exe`** from
   [Releases](https://github.com/Jssaan/couchpad/releases) and run it.
   Windows 10 or 11, 64-bit. No Python needed.
2. When it finishes, a window with a **QR code** opens: scan it with your
   phone's camera (same Wi‑Fi as the PC). Done.

The installer allows Couchpad through Windows Firewall (private networks
only) and, if you keep the box checked, starts it with Windows: it waits for
your phone using almost nothing and opens the full panel only when you visit
it. To see the QR again, open **Couchpad** from the Start menu.

> Windows may show "Windows protected your PC" because the installer isn't
> code-signed yet: click **More info → Run anyway**.

Uninstalling removes the firewall rule and autostart. Your data stays in
`%APPDATA%\Couchpad` (delete that folder to remove it too).

## Run from source

Python 3.10+:

```powershell
git clone https://github.com/Jssaan/couchpad.git
cd couchpad
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m couchpad
```

The same QR window opens on the PC: scan it with your phone's camera
and you're in, no password needed. A tray icon appears next to the clock;
its **"Pair a phone…"** entry shows the QR again and lists paired phones.

You can also type the address shown in the window (e.g. `192.168.0.15:8765`)
in the phone's browser and tap **"Pair this phone"**: the PC shows a
notification with a 4-digit code to allow or deny.

Prefer a password? `python -m couchpad --set-password` (optional).

### Windows Firewall

The installer does this for you. From source, if the phone can't connect,
allow the port once (as administrator) and make sure your Wi‑Fi network is
set to **Private**:

```powershell
netsh advfirewall firewall add rule name="Couchpad" dir=in action=allow protocol=TCP localport=8765 profile=private
```

### Start with Windows (on demand)

`couchpad --background` is a tiny "doorman" (0 % CPU, ~15 MB RAM from source,
~40 MB as the .exe) that waits for your phone. When you open the page it
starts the full panel, which shuts itself down after a few minutes without
use. The installer sets this up; from source, create a shortcut in
`shell:startup` that runs (with the repo folder as "Start in"):

```
<repo>\.venv\Scripts\pythonw.exe -m couchpad --background
```

## Security

- Local network only: requests from public IPs are rejected. **Do not**
  forward the port on your router.
- Phones are paired from the PC (QR or approval notification). Each one
  keeps a random token in a cookie; only its SHA-256 hash is stored, and
  removing a phone from the list cuts its access immediately.
- Optional password stored as a hash; 5 failed attempts lock it for 5 minutes.
- Session cookie is HttpOnly/SameSite, every action requires a CSRF token,
  and a strict Content Security Policy only allows Couchpad's own scripts.
- Traffic is plain HTTP inside your network — use it on networks you trust.
- While Couchpad runs, its tray icon is always visible on the PC.

Your data (config, activity log) lives in `%APPDATA%\Couchpad`, never in the
repository.

## Lightweight by design

Idle CPU ~0 %. Every screen only polls while it's open and visible on the
phone. Runs at low priority with Windows 11 EcoQoS, so it never steals
performance from a game.

## Project layout

```
couchpad/
  app.py          web server, security headers, pages
  auth.py         who can get in: paired phones, optional password, CSRF
  devices.py      paired phones (hashed tokens)
  pairing.py      QR links and approval requests
  local.py        endpoints only the PC's own window can use
  welcome.py      the window with the QR code
  pair_popup.py   the "allow this phone?" notification
  core.py         shared state (config, idle tracking)
  config.py       data folder and settings (standard library only)
  api/            JSON endpoints: power, system, media, remote
  winapi/         everything that talks to Windows
  templates/      HTML (Jinja)
  static/         CSS and JS, one file per screen
  tray.py         tray icon / on-demand mode
  launcher.py     the "doorman"
  countdown_popup.py  the cancel notification on the PC
packaging/        PyInstaller recipe and Inno Setup installer
tests/            pytest suite (uses a temporary data folder)
```

## Development

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m pyflakes couchpad tests
```

## Releasing

Bump `__version__` in `couchpad/__init__.py` (and `pyproject.toml`), then
push a tag: `git tag v0.2.0 && git push --tags`. GitHub Actions runs the
tests, builds `Couchpad.exe`, checks that it starts, compiles the installer
and publishes it on Releases. To build locally you need
[Inno Setup 6](https://jrsoftware.org/isinfo.php):

```powershell
.venv\Scripts\pip install -r requirements-build.txt
.venv\Scripts\python packaging\make_icon.py
.venv\Scripts\python packaging\make_version.py
.venv\Scripts\python -m PyInstaller --noconfirm packaging\couchpad.spec
iscc /DAppVersion=0.1.0 packaging\couchpad.iss
```

## Roadmap

1. ~~Clean project structure~~
2. ~~Easy first run: QR pairing, approval on the PC, paired devices list~~
3. ~~Installer with firewall rule and autostart, built by GitHub Actions~~
4. HTTPS, English UI, macOS.

## License

[MIT](LICENSE)
