---
name: RenderMotion
description: >
  Sistema para generar overlays animados transparentes (.mov) a partir de
  archivos HTML + GSAP, con mezcla dinámica de SFX y control de tiempos.
  Usa esta skill cuando el usuario quiera crear, renderizar, corregir o
  actualizar animaciones de overlay para TikTok/Reels, o cuando se mencione
  "RenderMotion", "overlay", "alerta animada", "render_session.py", "sesiones/" o "sfx".
---

# ID: RenderMotion
# RenderMotion — Producción de Overlays Animados (v2.2)

Habilidad centralizada para la creación, control de tiempos dinámicos, mezcla de efectos de sonido y renderizado de overlays premium con transparencia.

---

## 📁 Estructura Autocontenida por Sesión

Cada sesión en `sesiones/` es autocontenida e independiente:

```
sesiones/
└── <nombre_sesion>/
    ├── input/          # Archivos HTML a renderizar
    │   └── alerta.html
    ├── output/         # Videos transparentes (.mov) terminados
    │   └── alerta_v_a1b2c3.mov
    └── temp/           # Espacio de trabajo temporal y auditoría
        ├── render.log  # Registro completo de la sesión de render (FFMPEG/Playwright)
        └── [frames]    # Imágenes frame_0000.png (eliminadas automáticamente)
```

> [!NOTE]
> **Migración Automática:** Si hay archivos `.html` sueltos en la raíz de la carpeta de sesión, el script los migrará automáticamente a la subcarpeta `input/` durante la inicialización.

---

## 🏷️ Metadatos HTML Soportados (en `<head>`)

### OBLIGATORIO:
* **Identificador único de animación:**
  ```html
  <meta name="animation-id" content="mi_overlay">
  ```

### OPCIONALES (Control de Tiempos):
* **Duración total (segundos - default `4.0`):**
  ```html
  <meta name="animation-duration" content="5.0">
  ```
* **Duración del intro (entrada - default `0.4`):**
  ```html
  <meta name="animation-in-duration" content="0.4">
  ```
* **Duración del outro (salida - default `0.4`):**
  ```html
  <meta name="animation-out-duration" content="0.4">
  ```

### OPCIONALES (Efectos de Sonido - SFX):
Utilizan los alias registrados en la biblioteca `"sfx_library"` de `config.json`:
* **Sonido de entrada (inicia en t=0s):**
  ```html
  <meta name="sfx-in" content="whoosh_fast">
  ```
* **Sonido de fondo / loop continuo:**
  ```html
  <meta name="sfx-loop" content="clock_loop">
  ```
* **Sonido de salida (inicia en t = duración - outro_duration):**
  ```html
  <meta name="sfx-out" content="pop_out">
  ```

---

## ⚙️ Configuración (`config.json`)

Mapea los alias semánticos de SFX a los archivos físicos de audio reales. La lista completa de efectos SFX disponibles en `assets/sfx/` es:

* **Efectos Pop:** `pop_in` (Pop_in.wav), `pop_out` (Pop_out.wav), `bubble_pop` (bubble_pop.wav)
* **Efectos Whoosh/Swish:** `whoosh` (Whoosh.wav), `whoosh_fast` (whoosh_fast.wav), `whoosh_deep` (whoosh_deep.wav), `swish_cyber` (swish_cyber.wav)
* **Efectos Riser (Subidas):** `riser_heavy` (riser_heavy.wav), `riser_laser` (riser_laser.wav), `riser_short` (riser_short.wav)
* **Efectos UI / Sonidos:** `ui_click` / `click` (ui_click.wav), `ui_beep_double` / `beep` (ui_beep_double.wav), `keyboard_single` (keyboard_single.wav)
* **Efectos Cinematic & Impactos:** `cinematic_hit` / `hit` (cinematic_hit.wav), `metal_clang` (metal_clang.wav), `sub_bass_drop` (sub_bass_drop.wav)
* **Otros:** `cash` (cash.wav), `clock` / `clock_loop` (clock.wav), `glitch` (glitch.wav), `paper_rustle` (paper_rustle.wav)

Ejemplo de estructura de `config.json`:
```json
{
  "fps": 30,
  "duration_seconds": 4,
  "viewport": { "width": 720, "height": 1280 },
  "ffmpeg": {
    "codec": "png",
    "pixel_format": "rgba",
    "extension": "mov",
    "video_bitrate": "3M"
  },
  "sfx_library": {
    "pop_in": "assets/sfx/Pop_in.wav",
    "pop_out": "assets/sfx/Pop_out.wav",
    "whoosh_fast": "assets/sfx/whoosh_fast.wav",
    "clock_loop": "assets/sfx/clock.wav"
  }
}
```

---

## 🛠️ Funcionamiento y Flujo del Motor (`render_session.py`)

1. **Reutilización de Instancia:** Abre un navegador headless Playwright único para procesar secuencialmente todas las animaciones de la sesión activa, ahorrando memoria RAM y acelerando la ejecución.
2. **Congelamiento de Frames (Time-Seek):** Utiliza `gsap.exportRoot()` para aislar y buscar el fotograma exacto (`gsap.seek(t)`) en cada paso sin recurrir a esperas de tiempo real.
3. **Composición Compleja de SFX:**
   * Carga los streams de sonido mapeados.
   * Aplica `adelay` al sonido de salida y repite indefinidamente el loop (`-stream_loop -1`).
   * Combina las pistas mediante `amix`.
   * **Fundido de Salida (Fade-out):** Aplica un fundido de volumen `afade` de `0.2` segundos antes del final exacto del video.
4. **Registro de Logs:** Almacena la salida de Playwright y FFMPEG en `temp/render.log` y advierte de forma explícita en la terminal si se usan claves de SFX inexistentes o archivos perdidos.

---

## 🖱️ Capa Adaptadora y Menú Contextual (v2.3)

* **Adaptador Desacoplado (`context_adapter.py`):** Actúa como puente que recibe la ruta seleccionada por el usuario (archivo individual o carpeta completa) desde el menú contextual del sistema operativo y la registra en la cola.
* **Procesador de Cola Nivel OS (`render_session.py --path queue`):** Procesa de forma secuencial y limpia todos los archivos en cola, manteniendo una única ventana de terminal y abriendo/cerrando el navegador Playwright **solo una vez** en total para ahorrar recursos.
* **Reciclado de Contexto de Navegación:** El motor de renderizado recicla el contexto del navegador cada 10 renders completados para mantener la RAM limpia y estable frente a grandes volúmenes de archivos.
* **Instalador de Registro (`setup_context_menu.py`):** Configura la entrada `"Procesar con RenderMotion"` en el registro de Windows del usuario actual (`HKEY_CURRENT_USER\Software\Classes`), permitiendo instalar y desinstalar la funcionalidad sin requerir privilegios de administrador.

---

## 📝 Prompt Maestro para Generación con IA (v2.3)

> Actúa como **Director de Arte de Motion Graphics Senior** especializado en overlays y efectos visuales para TikTok, Reels y Shorts. Tu objetivo es crear un overlay animado de nivel premium utilizando HTML, CSS (Tailwind) y GSAP.
>
> ### ⚙️ CÓMO FUNCIONA EL MOTOR DE RENDER (IMPRESCINDIBLE COMPRENDER):
> 1. **Time-Seek Headless**: El motor abre la página en Chromium y congela el tiempo. Avanza fotograma a fotograma ejecutando `gsap.seek(t)`. No hay reproducción en tiempo real durante la captura.
> 2. **Captura Transparente**: Captura capturas de pantalla PNG con fondo transparente (`omit_background: true`) a 30 FPS y luego las une con FFMPEG.
> 3. **Mezcla Dinámica de Audio**: Mezcla las pistas de SFX (`sfx-in` en t=0s, `sfx-out` en el outro, y `sfx-loop` en bucle) aplicando un fade-out de volumen en los últimos `0.2` segundos.
>
> ### 🛑 QUÉ NO HACER (Causará fallos y errores de renderizado):
> * **NO usar Animaciones CSS (Keyframes o transiciones CSS)**: Como el tiempo real está congelado y el motor avanza usando `gsap.seek(t)`, las animaciones CSS tradicionales no se moverán o se verán estáticas. **Toda animación debe ser controlada estrictamente por GSAP**.
> * **NO usar sombras estándar (`box-shadow`, `drop-shadow`) sin márgenes**: Si un elemento toca los bordes del canvas y tiene sombra, la sombra se cortará abruptamente (efecto línea recta). Diseña sin sombras de bloque, o colócales un *padding* generoso.
> * **NO usar disparadores interactivos (`onclick`, `hover`, `mouseenter`)**: El renderizador es un bot automatizado que no interactúa con la pantalla. Las animaciones deben iniciarse solas y ser lineales en el tiempo.
> * **NO usar `wait_for_timeout` o esperas de reloj real (`setTimeout`, `setInterval`)**: No funcionarán con `gsap.seek` y congelarán la línea de tiempo.
>
> ### ✅ QUÉ SÍ HACER (Mejores prácticas):
> * **Estructura limpia**: Agrupa todo el diseño en un contenedor centrado con Tailwind: `<div class="w-full h-full flex items-center justify-center">`.
> * **Control estricto de tiempos**: Configura siempre los tags `<meta>` de tiempos exactos: `animation-duration`, `animation-in-duration`, `animation-out-duration`.
> * **Asignación de SFX semánticos**: Utiliza la biblioteca de SFX disponible (`pop_in`, `pop_out`, `whoosh`, `whoosh_fast`, `whoosh_deep`, `bubble_pop`, `cash`, `cinematic_hit`, `clock`, `glitch`, `keyboard_single`, `metal_clang`, `paper_rustle`, `riser_heavy`, `riser_laser`, `riser_short`, `sub_bass_drop`, `swish_cyber`, `ui_beep_double`, `ui_click`).
> * **Tipografía y Estilos Premium**: Carga fuentes de Google Fonts (ej. Montserrat, Outfit, Syne) y usa degradados modernos y efectos de cristal (*glassmorphism*).
> * **Línea de tiempo GSAP**: Declara una constante global `const tl = gsap.timeline();` autoejecutable para estructurar la coreografía de movimiento.
>
> **Estructura HTML Base:**
> ```html
> <!DOCTYPE html>
> <html lang="es">
> <head>
>   <meta charset="UTF-8">
>   <meta name="animation-id" content="nombre_unico">
>   <meta name="animation-duration" content="5.0">
>   <meta name="animation-in-duration" content="0.4">
>   <meta name="animation-out-duration" content="0.4">
>   <meta name="sfx-in" content="pop_in">
>   <meta name="sfx-out" content="pop_out">
>   <title>Overlay</title>
>   <script src="https://cdn.tailwindcss.com"></script>
>   <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
>   <style>
>     html, body {
>       background: transparent !important;
>       width: 100%; height: 100%;
>       overflow: hidden; margin: 0;
>     }
>   </style>
> </head>
> <body>
>   <div class="w-full h-full flex items-center justify-center">
>     <!-- Diseño del Overlay -->
>   </div>
>   <script>
>     const tl = gsap.timeline();
>     tl.to(...);
>   </script>
> </body>
> </html>
> ```
