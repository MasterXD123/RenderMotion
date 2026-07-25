# RenderMotion 🎬

**RenderMotion** es un motor de renderizado automatizado diseñado para convertir animaciones HTML (desarrolladas con Tailwind CSS y GSAP) en videos de alta calidad en formato **MOV con transparencia (canal alfa)**. Está optimizado para motion graphics aplicados a TikTok, Reels, Shorts y edición en CapCut o Premiere Pro.

---

## ✨ Características Clave

* **Transparencia Nativa:** Exportación directa a `.mov` con soporte transparente usando codificación PNG y pixel format RGBA.
* **Composición y Mezcla de Sonido (SFX):** Soporta efectos de entrada (`sfx-in`), salida (`sfx-out`) y bucles continuos (`sfx-loop`) mapeados en el HTML y mezclados mediante FFMPEG.
* **Control de Tiempos Dinámicos:** Lee la duración total (`animation-duration`), el tiempo de entrada y el tiempo de salida de las transiciones directamente de los tags `<meta>` del HTML.
* **Fundido Inteligente (Fade-out):** Aplica un fundido de salida automático a las pistas de audio mezcladas en los últimos `0.2` segundos para evitar cortes abruptos.
* **Estructura Autocontenida:** Agrupa la entrada (`input/`), la salida (`output/`) y los temporales/logs (`temp/`) de forma independiente para cada sesión de trabajo.
* **Optimizado:** Captura por cuadros congelando el tiempo de la línea de GSAP (`gsap.seek()`) sin esperas artificiales en tiempo real. Reutiliza el navegador Chromium (Playwright) para sesiones completas reduciendo drásticamente el consumo de RAM.
* **Auditoría e Historial (Logs):** Guarda toda la salida detallada de la renderización y FFMPEG en `temp/render.log` dentro de cada sesión para facilitar la depuración.

## 🖱️ Integración con Menú Contextual (Clic Derecho)

RenderMotion incluye una capa adaptadora desacoplada que permite procesar archivos `.html` o carpetas completas directamente desde el menú contextual (clic derecho) de Windows, exportando el resultado en la misma ubicación del archivo de origen (*in-place*).

### Características del Adaptador:
* **Procesamiento en Cola Única (Zero-Overhead):** Si seleccionas múltiples archivos a la vez, se procesarán todos secuencialmente dentro de una única ventana de consola compartiendo la misma instancia del navegador, reduciendo drásticamente el consumo de CPU y RAM.
* **Auto-Reciclaje de RAM:** El navegador se recicla cada 10 renders para evitar fugas de memoria y asegurar estabilidad con cientos de archivos.
* **Cierre Automático:** La ventana de terminal se cierra automáticamente al completar todos los trabajos de la cola.
* **Auto-Sanación:** Si el proceso es interrumpido de manera forzada, el sistema limpia los bloqueos residuales en la siguiente ejecución para evitar bloqueos.

### Instalación / Desinstalación
1. Coloca opcionalmente un icono en `assets/icon.ico`.
2. Ejecuta el script de configuración en tu terminal:
   ```bash
   python setup_context_menu.py
   ```
3. Selecciona `1` para instalar o `2` para desinstalar de forma limpia (no requiere permisos de administrador).
4. En Windows 11, haz clic derecho sobre un archivo o directorio, selecciona **"Mostrar más opciones"** y elige **"Procesar con RenderMotion"**.

---

## 📁 Estructura del Proyecto

```
RenderMotion/
├── config.json          # Configuración de viewport, FPS, codec y biblioteca de SFX
├── render_session.py    # Motor principal de renderizado y mezcla
├── requirements.txt     # Dependencias de Python
└── sesiones/             # Directorio que aloja tus sesiones de trabajo
    └── pack_tiktok_01/
        ├── input/       # Coloca aquí tus archivos .html a renderizar
        │   └── alerta.html
        ├── output/      # Videos .mov transparentes generados
        │   └── alerta_v_160856.mov
        └── temp/        # Logs de auditoría (render.log) y frames temporales
            └── render.log
```

---

## 🚀 Inicio Rápido

### 1. Requisitos Previos
Asegúrate de tener instalados `Python 3.10+` y `FFmpeg` en tu sistema.

### 2. Instalación de Dependencias
Instala los paquetes necesarios y el navegador headless de Playwright:
```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Ejecución del Render
Para iniciar el renderizado interactivo, ejecuta:
```bash
python render_session.py
```

O inicia el render directamente para una sesión específica usando el argumento `--session`:
```bash
python render_session.py --session pack_tiktok_01
```

---

## ⚙️ Configuración (`config.json`)

El archivo `config.json` define los parámetros globales del motor y la biblioteca semántica de efectos de sonido:

```json
{
  "fps": 30,
  "duration_seconds": 4,
  "viewport": {
    "width": 720,
    "height": 1280
  },
  "capture": {
    "scale_factor": 0.5
  },
  "ffmpeg": {
    "codec": "png",
    "pixel_format": "rgba",
    "extension": "mov",
    "video_bitrate": "3M",
    "cpu_used": 5,
    "deadline": "realtime"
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

## 🏷️ Metadatos Soportados en el HTML

En el `<head>` de cada archivo `.html`, puedes configurar los siguientes metadatos:

```html
<!-- OBLIGATORIO: Identificador de la animación -->
<meta name="animation-id" content="reloj_reversa">

<!-- OPCIONALES: Duraciones y Tiempos -->
<meta name="animation-duration" content="5.0">     <!-- Duración total del video -->
<meta name="animation-in-duration" content="0.4">   <!-- Duración de la transición de entrada -->
<meta name="animation-out-duration" content="0.4">  <!-- Duración de la transición de salida -->

<!-- OPCIONALES: Asignación de Efectos de Sonido (SFX) -->
<meta name="sfx-in" content="whoosh_fast">          <!-- Disparado al iniciar -->
<meta name="sfx-loop" content="clock_loop">         <!-- Loop continuo de fondo -->
<meta name="sfx-out" content="pop_out">             <!-- Disparado al salir -->
```
