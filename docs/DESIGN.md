# Diseño — getabflop

Documento vivo con las decisiones técnicas del proyecto. Resume el plan con el
que arrancó (diciembre de 2026) y se actualiza cuando un hito cambia algo.

## Objetivo

Al cambiar de ventana con **Alt+Tab** en KDE Plasma 6 (X11), la ventana saliente
se desliza fuera de la pantalla con una animación corta (~180 ms) y limpia,
mientras la ventana nueva ya está visible debajo.

## Restricciones y decisiones

| Decisión | Motivo |
|---|---|
| **Solo X11** | En Wayland no se puede observar el teclado global ni posicionar overlays sin permisos del compositor. Verificado: `XDG_SESSION_TYPE=x11`, extensión RECORD presente (opcode 146). |
| **No interceptar Alt+Tab** | KWin sigue gestionando su selector de tareas. Nos limitamos a observar las teclas con la extensión RECORD de X11, sin grabs ni root. |
| **Capturar al pulsar Tab** | KDE abre el selector al pulsar Tab, pero no cambia de ventana hasta soltar Alt. Capturamos la ventana activa en ese instante: aún es la saliente y el selector no la tapa. |
| **PySide6 (Qt6)** | Overlay ARGB sin bordes con `X11BypassWindowManagerHint`, `WA_TransparentForMouseEvents` y `WA_ShowWithoutActivating`. Además permite desarrollar los efectos en Windows. |
| **python-xlib** | `XGetImage` de la ventana, EWMH (`_NET_ACTIVE_WINDOW`, `_NET_CLIENT_LIST`), RECORD y Composite. Sin dependencias externas de captura. |
| **Daemon residente** | Qt tarda cientos de ms en arrancar; el daemon pre-crea los overlays y escucha en un `QLocalServer`. |
| **Imports X11 diferidos** | `getabflop` debe importarse y pasar los tests en Windows; lo específico de X11 vive en `getabflop.x11`. |
| **Licencia MIT** | Proyecto personal; PySide6/Qt es LGPLv3 y se enlaza dinámicamente, así que no condiciona la licencia del código propio. |

## Flujo en runtime (contrato para M3)

1. El daemon arranca en el login (`~/.config/autostart/getabflop.desktop`),
   crea la `QApplication` y los overlays ocultos.
2. RECORD detecta `Tab` con `Alt` pulsado → guarda `outgoing = _NET_ACTIVE_WINDOW`,
   captura con `XGetImage` (~10 ms) y anota la dirección.
3. Si llega `Escape` o no hay cambio de foco en 250 ms tras soltar → descarta sin
   mostrar nada.
4. Cambió `_NET_ACTIVE_WINDOW` → muestra el overlay con la captura y anima la
   duración efectiva → oculta.
5. Presupuesto total: < 300 ms; CPU en reposo ≈ 0 (el hilo RECORD bloquea).

## Módulos

| Módulo | Estado | Responsabilidad |
|---|---|---|
| `config.py` | M0 ✅ | Parseo TOML con validación estricta; `resolve_duration_ms` (factor de KDE, compresión por repetición, tope). |
| `easing.py` | M0 ✅ | Curvas puras `[0,1] → progreso` con registro por nombre. |
| `geometry.py` | M0 ✅ | `Rect`, `compute_direction` (dirección de salida de la losa). |
| `doctor.py` | M0 ✅ | Diagnóstico del entorno en tabla `OK/WARN/FAIL`. |
| `x11/capture.py` | M1 ✅ | `Capture` (bytes crudos + validación de stride/formato). |
| `x11/display.py` | M1 ✅ | Conexión, EWMH, ventana activa, geometría y `XGetImage` de la región visible. |
| `raster.py` / `snap.py` | M1 ✅ | `Capture` → `QImage` (RGB32/RGB16/RGB555) y comando `getabflop snap`. |
| `x11/record.py` | M3 | Contexto RECORD: press/release de la combinación configurada. |
| `overlay.py` | M2 | `QWidget` transparente sin bordes, un overlay por pantalla. |
| `effects.py` / `player.py` | M2 | Transformaciones por efecto y orquestación captura → animación. |
| `daemon.py` | M3 | `QApplication` residente + `QLocalServer` + hilo RECORD. |

## Configuración y tiempos

- `AnimationDurationFactor` se lee de `~/.config/kdeglobals` (`[KDE]`). `0`
  desactiva la animación; `0.5` la acelera a la mitad.
- Repetición rápida (< 400 ms entre triggers): cada repetición multiplica la
  duración por `0.75`, con suelo de 60 ms y sin superar nunca `max_duration_ms`.
- Efectos de la v0.1: `push`, `cover`, `zoom`, `fade`. Si el sistema pide
  reducir movimiento se usa `fade` de 120 ms.

## Riesgos

1. **Captura con ventanas ocluidas** (se valida en M1): con KWin en modo
   redirect debería salir limpia; plan B es recortar solo la región visible.
2. **Cambio de foco no detectado** (M3): timeout de 250 ms y animar igualmente.
3. **Overlay robando foco** (M2): mitigado con `X11BypassWindowManagerHint` y
   `WA_ShowWithoutActivating`.
4. **X11 tiene fecha de caducidad en Plasma**: limitación conocida y documentada;
   una futura versión para Wayland necesitaría un script de KWin.
