# getabflop

[![CI](https://github.com/StevenCuellar026/getabflop/actions/workflows/ci.yml/badge.svg)](https://github.com/StevenCuellar026/getabflop/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

Animación personalizada al cambiar de ventana con **Alt+Tab** en **KDE Plasma (sesión X11)**.

Cuando sueltas Alt, la ventana anterior se desliza fuera de la pantalla con una
transición corta y limpia, mientras la nueva ventana ya está viva debajo. Sin
tocar KWin, sin extensiones del compositor y sin permisos de root: `getabflop`
observa el atajo con la extensión RECORD de X11 y pinta un overlay Qt sobre una
captura de la ventana saliente.

> **Estado: M1 completado.** El esqueleto del proyecto, la configuración, el
> diagnóstico (`getabflop doctor`) y la captura de la ventana activa
> (`getabflop snap`) están listos. El overlay (M2) y la integración con Alt+Tab
> (M3) llegan en los siguientes hitos. Ver [Roadmap](#roadmap).

## Requisitos

- Debian 13 (Trixie) u otra distro con **KDE Plasma 6**
- Sesión **Plasma (X11)** — comprueba con `echo $XDG_SESSION_TYPE` → `x11`
- Compositing activo (por defecto en Plasma)
- Python 3.11+ (Trixie trae 3.13) y [`uv`](https://docs.astral.sh/uv/)

## Instalación

```bash
# Desde GitHub
uv tool install git+https://github.com/StevenCuellar026/getabflop

# O desde una copia local del repo
git clone https://github.com/StevenCuellar026/getabflop.git
cd getabflop
uv tool install .
```

La dependencia de Qt es **PySide6-Essentials** (solo `QtCore`/`QtGui`/`QtWidgets`,
sin Addons ni WebEngine), así que la instalación es bastante ligera.

## Uso

```bash
getabflop doctor          # diagnostica tu entorno
getabflop snap            # guarda la ventana activa en getabflop-snap.png
getabflop snap -o otra.png --window 0x3a00007
getabflop --version
```

`snap` captura la parte visible de la ventana con `XGetImage` y la guarda como
PNG. Es la herramienta de depuración de M1: sirve para comprobar que la captura
sale limpia aunque haya otras ventanas encima y que los colores son correctos.

`doctor` comprueba, en este orden:

| Comprobación | Qué verifica |
|---|---|
| Sesión | `XDG_SESSION_TYPE=x11` y `DISPLAY` presente (falla en Wayland) |
| python-xlib | Dependencia instalada |
| Conexión X11 | Se puede abrir el display |
| Extensión RECORD | Presente: permite observar Alt+Tab sin interceptarlo |
| Compositing | Extensión Composite y `_NET_WM_CM_S0` con dueño (KWin) |
| Gestor de ventanas | Nombre EWMH (`_NET_WM_NAME` de KWin) |
| Pantalla | Geometría de la pantalla X11 |
| PySide6 | Disponible (obligatorio en Linux, opcional en Windows) |
| Configuración | El `config.toml` existe o se usan los valores por defecto |

Código de salida `0` si todo está `OK`/`WARN`, `1` si algo está en `FAIL`.

## Configuración

Ruta: `~/.config/getabflop/config.toml` (o `$XDG_CONFIG_HOME/getabflop/config.toml`).
Todos los valores son opcionales; estos son los predeterminados:

```toml
[general]
enabled = true
respect_kde_animation_speed = true   # multiplica la duración por AnimationDurationFactor de kdeglobals
duration_ms = 180                    # 40..2000
fps = 60                             # 15..240

[trigger]
keys = "alt+tab"
reverse_keys = "alt+shift+tab"
same_app_keys = "alt+grave"          # Alt+` : ventanas de la misma app
cancel_keys = "escape"

[effect]
name = "push"                        # push | cover | zoom | fade
direction = "auto"                   # auto | left | right
shadow = true
edge_highlight = true
ghost_fade_ms = 60                   # 0..500

[performance]
compress_on_repeat = true            # Alt+Tab repetido acorta la animación (×0.75, suelo 60 ms)
max_duration_ms = 320                # 40..2000
```

Las claves desconocidas o con valores fuera de rango producen un error claro al
cargar (y `doctor` lo muestra como `FAIL`).

## Cómo funciona

```
Alt+Tab  ──►  XRecord detecta Tab con Alt pulsado
                 └─►  captura la ventana activa (XGetImage, ~10 ms)
Alt suelto ─►  KWin cambia de ventana (_NET_ACTIVE_WINDOW)
                 └─►  overlay Qt: slide-out de la captura + fade (~180 ms)
                 └─►  ocultar. Si se canceló con Esc, no se muestra nada.
```

- **No secuestra Alt+Tab**: KWin sigue gestionando su selector de tareas.
- **Daemon residente**: evita los cientos de ms de arranque en frío de Qt.
- **Dirección automática**: hacia dónde sale la ventana saliente se deduce del
  orden en `_NET_CLIENT_LIST` y de si pulsaste Shift.
- **Integración con KDE**: respeta `AnimationDurationFactor` de `kdeglobals`.

Más detalle en [`docs/DESIGN.md`](docs/DESIGN.md).

## Roadmap

| Hito | Contenido | Estado |
|---|---|---|
| M0 | Repo, licencia, `pyproject.toml`, configuración, easing/geometría, `doctor`, CI | ✅ |
| M1 | `getabflop snap`: captura de la ventana activa a PNG | ✅ |
| M2 | `getabflop demo`: overlay Qt y efectos sobre una captura | ⏳ |
| M3 | Daemon + XRecord: Alt+Tab real, cancelación, repetición | ⏳ |
| M4 | Catálogo de efectos, config con hot-reload, autostart | ⏳ |
| M5 | v0.1.0: README con GIFs y publicación | ⏳ |

## Desarrollo

El proyecto se puede desarrollar y testear en Windows: todo lo específico de
X11 vive en `src/getabflop/x11/` con imports diferidos, y los tests no
necesitan servidor gráfico.

```bash
uv sync                       # crea .venv e instala con dependencias de desarrollo
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
```

Estructura:

```
src/getabflop/
├─ __main__.py     # CLI: doctor | snap | demo | daemon | config
├─ config.py       # TOML, validación y duración efectiva
├─ doctor.py       # diagnóstico del entorno
├─ easing.py       # curvas de animación
├─ geometry.py     # Rect y dirección de salida (puro)
├─ raster.py       # Capture (bytes X11) → QImage
├─ snap.py         # comando `getabflop snap`
└─ x11/            # backend X11 (python-xlib, imports diferidos)
   ├─ capture.py   # Capture: datos crudos + validación de formato
   └─ display.py   # conexión, EWMH, geometría y XGetImage
```

## Licencia

MIT © 2026 Steven Cuellar. Ver [LICENSE](LICENSE).
