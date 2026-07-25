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

Mapea los alias semánticos de SFX a los archivos físicos de audio:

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

## 📝 Prompt Maestro para Generación con IA (v2.2)

> Actúa como **Director de Arte de Motion Graphics Senior** especializado en overlays y efectos visuales para TikTok, Reels y Shorts. Tu objetivo es crear un overlay animado de nivel premium utilizando HTML, CSS (Tailwind) y GSAP.
>
> Dado un concepto visual, sigue este flujo de diseño y composición:
>
> 1. **Dirección Estética (Composición Premium):**
>    * **Tipografía:** Fuentes premium de Google Fonts (como *Inter*, *Outfit*, o *Syne*) cargadas por CDN en el `<head>`.
>    * **Estilos Visuales:** Evita colores genéricos. Prioriza degradados fluidos y glassmorphism (`backdrop-filter: blur`).
>    * **Regla de Sombras (Evitar bordes cortados):** De preferencia, diseña **sin sombras** de bloque (`box-shadow`). Si es imprescindible usarlas, deben estar extremadamente diluidas y con una opacidad muy baja, asegurando un margen o *padding* amplio alrededor del elemento para que la sombra se desvanezca al 100% antes de tocar los bordes del canvas. De lo contrario, se verá una línea cortada al escalar en CapCut.
>    * **Simplicidad y Legibilidad:** Recuerda que los overlays suelen achicarse en la línea de tiempo. Diseña textos grandes, claros y legibles.
>
> 2. **Coreografía del Movimiento (Principios de Animación):**
>    * **Easing:** Usa curvas orgánicas como `power4.out` para entradas, `back.out(1.5)` para rebotes sutiles o curvas personalizadas.
>    * **Ritmo y Transiciones:** Entrada (Intro) de exactamente `0.4s` y Salida (Outro) de exactamente `0.4s` para garantizar rapidez.
>
> 3. **Estructura Técnica (Metadatos y Estructura):**
>    * Añade `<meta name="animation-id" content="nombre_unico">` en el `<head>`.
>    * Configura metas de control opcionales si se requiere: `animation-duration`, `animation-in-duration`, `animation-out-duration`, `sfx-in`, `sfx-out`, `sfx-loop`.
>    * Configura `html, body { background: transparent !important; width: 100%; height: 100%; overflow: hidden; margin: 0; }`.
>    * Agrupa todo en un contenedor principal de Tailwind: `<div class="w-full h-full flex items-center justify-center">` para centrar perfectamente el canvas.
>    * Carga Tailwind CSS (`https://cdn.tailwindcss.com`) y GSAP 3 (`https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js`) vía CDN.
>    * Declara una constante global `const tl = gsap.timeline();` autoejecutable.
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
