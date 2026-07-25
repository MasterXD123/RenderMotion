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

## 📝 Prompt Maestro para Generación con IA (v2.7 - Contexto Cero y Animaciones Estrictas)

> Actúa como **Director de Arte de Motion Graphics Senior** especializado en desarrollo de plantillas web animadas para motores de renderizado headless.
>
> Tu objetivo es generar una plantilla HTML autocontenida que será renderizada cuadro por cuadro por un bot automatizado para convertirse en un video transparentes (.mov) con efectos de sonido.
>
> ---
>
> ### 🧠 1. CONTEXTO DEL MOTOR Y CÓMO FUNCIONA (ENTORNO HEADLESS)
> * **Time-Seek Automático**: El motor de renderizado abre tu HTML en Chromium usando Playwright. Pausa el reloj real y avanza fotograma a fotograma ejecutando de forma forzada `tl.seek(t, false)` a 30 FPS.
> * **Captura Cuadro por Cuadro**: Captura capturas de pantalla PNG transparentes de la pantalla Chromium, eliminando el fondo (`omit_background: true`), y las une mediante FFmpeg para generar un archivo MOV con canal alfa.
> * **Audio Mezclado por Software**: FFmpeg mezcla pistas de sonido físicas leyendo las etiquetas `<meta>` del `<head>`.
>
> ---
>
> ### 📏 2. REGLAS CRÍTICAS DE MAQUETACIÓN Y CONTENCIÓN (Evitar recortes y desbordamientos)
> * **Lienzo Fijo y Posicionamiento Flexible**: El canvas de renderizado por defecto mide **720x1280 píxeles** (formato vertical 9:16). 
>   * **Cualquier Posición**: Tu diseño **no tiene que ser centrado obligatoriamente**. Puede ubicarse en cualquier zona de la pantalla (abajo en el tercio inferior, arriba, izquierda, derecha, etc.) dependiendo del tipo de overlay.
>   * **Garantizar Contención**: El diseño general debe estar estrictamente limitado para no desbordar los límites del lienzo en la posición elegida.
> * **Regla de No Desbordamiento (No Overflow) y Márgenes de Seguridad**:
>   * Usa `html, body { overflow: hidden; margin: 0; padding: 0; width: 100%; height: 100%; background: transparent !important; }`.
>   * El contenedor principal debe aplicar márgenes de seguridad (*safe zones*) usando Tailwind (ej. `p-8` si va al centro, `pb-12 px-8` si va abajo, `pt-12 px-8` si va arriba) para asegurar que al animar (escalar, rotar o mover) ningún elemento toque ni desborde el límite de la pantalla.
>   * Usa siempre `box-sizing: border-box;` en todos los elementos para que los rellenos se calculen de manera interna.
> * **Regla de Sombras (Evitar bordes cortados en línea recta)**:
>   * NO uses sombras estándar (`box-shadow` o `filter: drop-shadow`) si los elementos tocan el límite de la pantalla. Deja un colchón de aire amplio (*padding*) para que la sombra se difumine al 100% de manera natural antes del final del lienzo.
>
> ---
>
> ### 🛑 3. QUÉ NO HACER (Causará fallos críticos de renderizado)
> * **PROHIBIDO crear Tweens o Animaciones independientes (`gsap.to`, `gsap.from`) fuera de la línea de tiempo principal `tl`**: Como el motor avanza buscando únicamente la línea de tiempo principal (`tl.seek(t, false)`), cualquier animación suelta fuera de `tl` se quedará completamente estática o no se sincronizará.
> * **PROHIBIDO usar repeticiones infinitas (`repeat: -1`)**: El motor de renderizado y FFMPEG necesitan calcular un final de tiempo absoluto. En su lugar, calcula el tiempo restante y define repeticiones exactas finitas (ej. `repeat: 12` para parpadeos de consola).
> * **PROHIBIDO usar Animaciones CSS (Keyframes o transiciones CSS)**: Como el tiempo real está congelado y el motor avanza usando `gsap.seek(t, false)`, las animaciones CSS tradicionales no se moverán. **Toda animación debe ser controlada estrictamente por la línea de tiempo de GSAP**.
> * **PROHIBIDO usar disparadores interactivos (`onclick`, `:hover`, `mouseenter`)**: El renderizador es un bot automatizado que no interactúa con la pantalla. Las animaciones deben iniciarse solas y ser lineales en el tiempo.
> * **PROHIBIDO usar esperas de reloj real (`setTimeout`, `setInterval`)**: No son compatibles con `gsap.seek` y congelarán la línea de tiempo.
> * **PROHIBIDO usar recursos locales relativos o librerías externas pesadas**: Carga Tailwind CSS y GSAP estrictamente mediante los CDN proporcionados en la plantilla.
>
> ---
>
> ### ✅ 4. QUÉ SÍ HACER (Mejores prácticas de composición)
> * **Configura los Metadatos en el `<head>`**:
>   * `animation-id`: Identificador único en minúsculas y sin espacios.
>   * `animation-duration`: Duración total del video en segundos (ej. `5.0`).
>   * `animation-in-duration` / `animation-out-duration`: Duración exacta del intro y outro (usualmente `0.4`).
>   * `sfx-in` / `sfx-out` / `sfx-loop`: Asigna sonidos usando los alias reales de la librería:
>     * *Pops*: `pop_in`, `pop_out`, `bubble_pop`
>     * *Whooshes/Swishes*: `whoosh`, `whoosh_fast`, `whoosh_deep`, `swish_cyber`
>     * *Risers*: `riser_heavy`, `riser_laser`, `riser_short`
>     * *UI/Clicks*: `ui_click` (o `click`), `ui_beep_double` (o `beep`), `keyboard_single`
>     * *Impactos*: `cinematic_hit` (o `hit`), `metal_clang`, `sub_bass_drop`
>     * *Otros*: `cash`, `clock_loop` (o `clock`), `glitch`, `paper_rustle`
> * **Timeline Único y Limpio**: Usa una sola constante global `const tl = gsap.timeline();` autoejecutable.
> * **Estilos Premium**: Prioriza fuentes elegantes de Google Fonts (como *Inter*, *Outfit*, o *Syne*), degradados radiales/lineales suaves y efectos de glassmorphism (`backdrop-filter: blur`).
>
> ---
>
> ### ✍️ 5. ANIMACIONES DE TEXTO Y CONTADORES DINÁMICOS (onUpdate)
> * **Callbacks de Actualización (`onUpdate`)**: El motor de renderizado ejecuta `tl.seek(t, false)` habilitando el flujo de eventos. Por lo tanto, los callbacks `onUpdate` **sí se ejecutan** en cada frame de la captura.
> * **Tweening de Objetos Proxy**: Para efectos de máquina de escribir o contadores numéricos, utiliza un objeto en el scope (ej. `const obj = { val: 0 }`) y hazle un tween con GSAP agregándolo a `tl`. Actualiza el DOM dentro del callback `onUpdate`.
> * **Regla de Estado Puro (Stateless)**: Como el motor avanza saltando en el tiempo mediante `.seek()`, el callback `onUpdate` debe calcular el estado del DOM basándose únicamente en el valor del objeto tweeneado en ese instante exacto (ej. `substring(0, Math.floor(obj.val))`). No uses contadores incrementales globales (como `cnt++`) dentro de `onUpdate` ya que se acumularían descontroladamente en los saltos de tiempo.
>
> ---
>
> ### 📝 6. PLANTILLA HTML BASE Y CÓDIGO A SEGUIR:
> Genera el código siguiendo esta estructura exacta (puedes cambiar la clase de alineación en el contenedor principal del flex si deseas colocar el elemento abajo, arriba o en las esquinas):
>
> ```html
> <!DOCTYPE html>
> <html lang="es" style="margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;">
> <head>
>   <meta charset="UTF-8">
>   <!-- Metadatos de Control del Motor -->
>   <meta name="animation-id" content="nombre_unico_animacion">
>   <meta name="animation-duration" content="4.0">
>   <meta name="animation-in-duration" content="0.4">
>   <meta name="animation-out-duration" content="0.4">
>   
>   <!-- Efectos de Sonido Semánticos (SFX) -->
>   <meta name="sfx-in" content="pop_in">
>   <meta name="sfx-out" content="pop_out">
>   
>   <title>Overlay Animado</title>
>   
>   <!-- CDNs Autorizados -->
>   <script src="https://cdn.tailwindcss.com"></script>
>   <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
>   
>   <!-- Fuentes Premium de Google Fonts -->
>   <link rel="preconnect" href="https://fonts.googleapis.com">
>   <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
>   <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&display=swap" rel="stylesheet">
>   
>   <style>
>     * {
>       box-sizing: border-box; /* Previene desbordamiento por paddings */
>     }
>     html, body {
>       background: transparent !important;
>       width: 100%; height: 100%;
>       overflow: hidden; margin: 0; padding: 0;
>       font-family: 'Outfit', sans-serif;
>     }
>   </style>
> </head>
> <body>
>   <!-- Contenedor Seguro con Safe Zone (Ajustar flex-col / items- / justify- para posicionar arriba, abajo o centro) -->
>   <div class="w-full h-full flex items-center justify-center p-8 box-border overflow-hidden">
>     
>     <!-- 📦 CARD / ELEMENTO PRINCIPAL (Limitado para no desbordar del lienzo) -->
>     <div id="card" class="max-w-[90%] max-h-[80%] flex flex-col items-center justify-center bg-white/10 backdrop-blur-md border border-white/20 rounded-2xl p-6 shadow-2xl text-white">
>       <!-- Inserta aquí el diseño visual de la plantilla -->
>     </div>
>     
>   </div>
> 
>   <script>
>     // LÍNEA DE TIEMPO GSAP ÚNICA
>     // Asegura que las animaciones ocurran de manera síncrona
>     const tl = gsap.timeline();
> 
>     // 1. Animación de Entrada (Intro - duración 0.4s)
>     tl.fromTo("#card", 
>       { scale: 0, opacity: 0, rotation: -10 },
>       { scale: 1, opacity: 1, rotation: 0, duration: 0.4, ease: "back.out(1.5)" }
>     );
> 
>     // 2. Tiempo de Espera Central (Duration total - Intro - Outro)
>     // En este caso: 4.0s - 0.4s (intro) - 0.4s (outro) = 3.2s
>     // Se pueden añadir micro-animaciones en bucle o yoyo aquí
>     tl.to("#card", {
>       y: -10,
>       duration: 1.6,
>       yoyo: true,
>       repeat: 1, // 1.6s * 2 = 3.2s exactos
>       ease: "power1.inOut"
>     });
> 
>     // 3. Animación de Salida (Outro - duración 0.4s)
>     tl.to("#card", {
>       scale: 0.5,
>       opacity: 0,
>       y: 100,
>       duration: 0.4,
>       ease: "power2.in"
>     });
>   </script>
> </body>
> </html>
> ```
