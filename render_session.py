"""
Motor de renderizado de overlays animados (v2.1 - Optimizado para maquinas modestas)

Cambios clave respecto a v2.0:
  1. Se elimina el wait_for_timeout() por frame -> el render ya no depende
     del reloj real, solo del tiempo que tarda cada captura. Esto puede
     acelerar el proceso varias veces.
  2. Captura opcional a resolucion reducida (capture.scale_factor en config.json)
     y escalado posterior en ffmpeg -> menos carga sobre Chromium/Playwright.
  3. ffmpeg usa -cpu-used y -deadline realtime para acelerar la codificacion VP9,
     que es lenta por diseno.
  4. Se reutiliza un unico browser/context para todos los renders de la sesion,
     evitando abrir y cerrar Chromium por cada archivo (ahorra RAM y tiempo).
  5. Manejo de errores mas defensivo (falta ffmpeg, falta html, etc).
"""

import os
import sys
import json
import subprocess
import glob
import hashlib
import shutil
from bs4 import BeautifulSoup
import inquirer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')


# --------------------------------------------------------------------------
# 1. Configuracion
# --------------------------------------------------------------------------
def load_config():
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ Error: No se encontró el archivo de configuración '{CONFIG_FILE}'.")
        sys.exit(1)
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def check_dependencies():
    if shutil.which('ffmpeg') is None:
        print("❌ Error: 'ffmpeg' no está instalado o no está en el PATH.")
        print("   Instálalo con: sudo apt install ffmpeg (Linux) / brew install ffmpeg (Mac)")
        sys.exit(1)


CONFIG = load_config()
check_dependencies()

SESSIONS_DIR = os.path.join(BASE_DIR, CONFIG['paths']['sessions_dir'])

os.makedirs(SESSIONS_DIR, exist_ok=True)


# --------------------------------------------------------------------------
# 2. Utilidades
# --------------------------------------------------------------------------
def get_file_hash(filepath):
    """ Genera hash MD5 único según el contenido del archivo """
    hasher = hashlib.md5()
    with open(filepath, 'rb') as f:
        hasher.update(f.read())
    return hasher.hexdigest()[:6]


def extract_animation_info(html_path):
    """ Extrae ID base y metadatos de configuración y calcula el hash de la versión """
    try:
        with open(html_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
            
            # Helper para obtener el contenido de meta tags
            def get_meta(name):
                meta = soup.find('meta', attrs={'name': name})
                return meta.get('content').strip() if meta and meta.get('content') else None

            base_id = get_meta('animation-id')

            if base_id:
                content_hash = get_file_hash(html_path)
                versioned_id = f"{base_id}_v_{content_hash}"
                
                # Lectura de duraciones con fallbacks
                try:
                    duration_meta = get_meta('animation-duration')
                    duration = float(duration_meta) if duration_meta else float(CONFIG['duration_seconds'])
                except (ValueError, TypeError):
                    duration = float(CONFIG['duration_seconds'])
                    
                try:
                    in_meta = get_meta('animation-in-duration')
                    in_duration = float(in_meta) if in_meta else 0.4
                except (ValueError, TypeError):
                    in_duration = 0.4
                    
                try:
                    out_meta = get_meta('animation-out-duration')
                    out_duration = float(out_meta) if out_meta else 0.4
                except (ValueError, TypeError):
                    out_duration = 0.4
                
                info = {
                    'base_id': base_id,
                    'versioned_id': versioned_id,
                    'duration': duration,
                    'in_duration': in_duration,
                    'out_duration': out_duration,
                    'sfx_in': get_meta('sfx-in'),
                    'sfx_out': get_meta('sfx-out'),
                    'sfx_loop': get_meta('sfx-loop'),
                }
                return info
    except Exception as e:
        print(f"⚠️ Error al leer {os.path.basename(html_path)}: {e}")
    return None


# --------------------------------------------------------------------------
# 3. Renderizado (optimizado)
# --------------------------------------------------------------------------
def render_html_to_video(page, html_path, output_video, info, temp_path):
    """
    Captura frames usando una página ya creada (reutilizada entre renders)
    y exporta con la configuración cargada.
    """
    os.makedirs(temp_path, exist_ok=True)
    log_file_path = os.path.join(temp_path, 'render.log')

    with open(log_file_path, 'a', encoding='utf-8') as log_f:
        log_f.write(f"\n=========================================\n")
        log_f.write(f"INICIANDO RENDER: {os.path.basename(html_path)}\n")
        log_f.write(f"=========================================\n")

        try:
            # Limpiar frames anteriores
            for f in glob.glob(os.path.join(temp_path, '*.png')):
                os.remove(f)

            fps = CONFIG['fps']
            duration = info['duration'] if info else CONFIG['duration_seconds']
            total_frames = int(duration * fps)

            msg = f"   🎥 Capturando frames a {fps} FPS ({duration}s = {total_frames} cuadros)...\n"
            print(msg.strip())
            log_f.write(msg)

            # Convertir ruta a formato URL file:/// compatible (especialmente para Windows)
            normalized_path = os.path.abspath(html_path).replace('\\', '/')
            if not normalized_path.startswith('/'):
                normalized_path = '/' + normalized_path
            
            page_url = f"file://{normalized_path}"
            log_f.write(f"Página: {page_url}\n")
            page.goto(page_url)
            
            # Evitar cuelgues indefinidos si falla la conexión a internet/CDN
            try:
                page.wait_for_load_state("load", timeout=10000)
            except Exception as e:
                warn_msg = f"   ⚠️ Advertencia al esperar la carga de la página: {e}\n"
                print(warn_msg.strip())
                log_f.write(warn_msg)

            # Inicializa GSAP forzando un tick; sin esto seek() no funciona porque el
            # timeline no ha sido registrado en headless (no hay RAF ejecutándose).
            page.evaluate("() => { if (window.gsap) gsap.ticker.tick(); }")

            # OPTIMIZACIÓN CLAVE: sin wait_for_timeout().
            # Congelamos el tiempo de la animación con gsap.seek() y capturamos
            # inmediatamente. Para dar soporte a timelines pausados/independientes,
            # agrupamos todo usando gsap.exportRoot() la primera vez.
            page.evaluate("""() => {
                if (window.gsap && !window._renderRootTimeline) {
                    window._renderRootTimeline = gsap.exportRoot({ paused: true });
                }
            }""")

            for frame in range(total_frames):
                t = frame / fps
                page.evaluate(f"""() => {{
                    if (window.gsap) {{
                        if (window._renderRootTimeline) {{
                            window._renderRootTimeline.seek({t});
                        }}
                        gsap.globalTimeline.seek({t});
                    }}
                }}""")
                frame_path = os.path.join(temp_path, f"frame_{frame:04d}.png")
                page.screenshot(path=frame_path, omit_background=True)

            codec = CONFIG['ffmpeg']['codec']
            msg_export = f"   ⚙️ Exportando video con transparencia ({codec} @ {fps} FPS)...\n"
            print(msg_export.strip())
            log_f.write(msg_export)

            scale_factor = CONFIG.get('capture', {}).get('scale_factor', 1.0)
            
            # Resolver efectos de sonido (SFX)
            sfx_in_key = info.get('sfx_in') if info else None
            sfx_out_key = info.get('sfx_out') if info else None
            sfx_loop_key = info.get('sfx_loop') if info else None

            sfx_in_file = CONFIG.get('sfx_library', {}).get(sfx_in_key) if sfx_in_key else None
            sfx_out_file = CONFIG.get('sfx_library', {}).get(sfx_out_key) if sfx_out_key else None
            sfx_loop_file = CONFIG.get('sfx_library', {}).get(sfx_loop_key) if sfx_loop_key else None

            def resolve_sfx_path(key, rel_path):
                if not rel_path:
                    if key:
                        warn = f"   ⚠️ Advertencia: El sonido '{key}' no está registrado en la biblioteca 'sfx_library' de config.json.\n"
                        print(warn.strip())
                        log_f.write(warn)
                    return None
                abs_path = os.path.join(BASE_DIR, rel_path)
                if os.path.exists(abs_path):
                    return abs_path
                else:
                    warn = f"   ⚠️ Advertencia: El archivo '{rel_path}' asignado a '{key}' no existe en el disco.\n"
                    print(warn.strip())
                    log_f.write(warn)
                    return None

            sfx_in_path = resolve_sfx_path(sfx_in_key, sfx_in_file)
            sfx_out_path = resolve_sfx_path(sfx_out_key, sfx_out_file)
            sfx_loop_path = resolve_sfx_path(sfx_loop_key, sfx_loop_file)

            # Construcción de comando FFMPEG (con o sin mezcla de audio)
            audio_inputs_cmd = []
            filter_complex_parts = []
            mix_inputs = []
            audio_index = 1

            if sfx_in_path:
                audio_inputs_cmd += ['-i', sfx_in_path]
                mix_inputs.append(f"[{audio_index}:a]")
                audio_index += 1

            if sfx_loop_path:
                audio_inputs_cmd += ['-stream_loop', '-1', '-i', sfx_loop_path]
                mix_inputs.append(f"[{audio_index}:a]")
                audio_index += 1

            if sfx_out_path:
                audio_inputs_cmd += ['-i', sfx_out_path]
                out_delay = int(max(0.0, duration - info.get('out_duration', 0.4)) * 1000)
                filter_complex_parts.append(f"[{audio_index}:a]adelay={out_delay}:all=1[a_out]")
                mix_inputs.append("[a_out]")
                audio_index += 1

            has_audio = len(mix_inputs) > 0

            ffmpeg_cmd = [
                'ffmpeg', '-y',
                '-framerate', str(fps),
                '-i', os.path.join(temp_path, 'frame_%04d.png'),
            ] + audio_inputs_cmd

            if has_audio:
                inputs_str = "".join(mix_inputs)
                fade_start = max(0.0, duration - 0.2)
                filter_complex_parts.append(f"{inputs_str}amix=inputs={len(mix_inputs)}:dropout_transition=99999[mixed_temp]")
                filter_complex_parts.append(f"[mixed_temp]afade=t=out:st={fade_start}:d=0.2[mixed_audio]")
                
                # Filtros complejos de audio
                ffmpeg_cmd += ['-filter_complex', ";".join(filter_complex_parts)]
                
                # Filtro de video si requiere escalado
                if scale_factor and scale_factor != 1.0:
                    target_w = CONFIG['viewport']['width']
                    target_h = CONFIG['viewport']['height']
                    ffmpeg_cmd += ['-vf', f'scale={target_w}:{target_h}:flags=lanczos']
                    
                # Mapeos de flujos
                ffmpeg_cmd += ['-map', '0:v', '-map', '[mixed_audio]', '-c:a', 'aac']
            else:
                if scale_factor and scale_factor != 1.0:
                    target_w = CONFIG['viewport']['width']
                    target_h = CONFIG['viewport']['height']
                    ffmpeg_cmd += ['-vf', f'scale={target_w}:{target_h}:flags=lanczos']

            ffmpeg_cmd += [
                '-c:v', codec,
                '-pix_fmt', CONFIG['ffmpeg']['pixel_format'],
                '-b:v', CONFIG['ffmpeg']['video_bitrate'],
                '-cpu-used', str(CONFIG['ffmpeg'].get('cpu_used', 4)),
                '-deadline', CONFIG['ffmpeg'].get('deadline', 'realtime'),
                '-t', f"{duration:.3f}",
                output_video
            ]

            log_f.write(f"Comando FFMPEG: {' '.join(ffmpeg_cmd)}\n\n")
            log_f.flush()

            result = subprocess.run(ffmpeg_cmd, stdout=log_f, stderr=log_f)
            if result.returncode != 0:
                err_msg = f"   ❌ ffmpeg falló. Consulta el log completo en: {log_file_path}"
                print(err_msg)
                log_f.write(f"\nERROR: FFMPEG falló con código {result.returncode}\n")

        finally:
            # Limpieza robusta garantizada de archivos PNG únicamente
            for f in glob.glob(os.path.join(temp_path, '*.png')):
                try:
                    os.remove(f)
                except Exception:
                    pass


# --------------------------------------------------------------------------
# 4. Flujo principal
# --------------------------------------------------------------------------
def main():
    print(f"🎬 --- MOTOR PYTHON (CONFIG: {CONFIG['fps']} FPS | "
          f"{CONFIG['viewport']['width']}x{CONFIG['viewport']['height']}) --- 🎬\n")

    import argparse
    parser = argparse.ArgumentParser(description="Motor de renderizado de overlays animados")
    parser.add_argument('--session', type=str, help="Nombre de la sesión a procesar")
    args, unknown = parser.parse_known_args()

    if args.session:
        session_name = args.session
    else:
        existing_sessions = [d for d in os.listdir(SESSIONS_DIR) if os.path.isdir(os.path.join(SESSIONS_DIR, d))]
        choices = ['✨ Crear una nueva sesión'] + [f"📁 Sesión: {s}" for s in existing_sessions]

        questions = [inquirer.List('session', message="¿Qué deseas hacer?", choices=choices)]
        answers = inquirer.prompt(questions)
        if answers is None:
            return
        selected_option = answers['session']

        if selected_option.startswith('✨'):
            new_name = inquirer.prompt([inquirer.Text('name', message="Nombre de la nueva sesión")])['name'].strip()
            session_name = new_name
            os.makedirs(os.path.join(SESSIONS_DIR, session_name), exist_ok=True)
            print(f"\n📂 Carpeta de sesión creada: /{CONFIG['paths']['sessions_dir']}/{session_name}/")
            print("👉 Guarda ahí tus archivos .html y vuelve a ejecutar el script.")
            return
        else:
            session_name = selected_option.replace('📁 Sesión: ', '')

    session_path = os.path.join(SESSIONS_DIR, session_name)
    input_path = os.path.join(session_path, 'input')
    output_path = os.path.join(session_path, 'output')
    temp_path = os.path.join(session_path, 'temp')

    # Crear directorios de sesión
    os.makedirs(input_path, exist_ok=True)
    os.makedirs(output_path, exist_ok=True)
    os.makedirs(temp_path, exist_ok=True)

    # Migración automática de archivos HTML desde la raíz de la sesión a /input/
    html_files_in_root = [f for f in os.listdir(session_path) if f.endswith('.html')]
    if html_files_in_root:
        print(f"📦 Estructura antigua detectada. Migrando {len(html_files_in_root)} archivos .html a la subcarpeta /input/...")
        for f in html_files_in_root:
            shutil.move(os.path.join(session_path, f), os.path.join(input_path, f))

    html_files = [f for f in os.listdir(input_path) if f.endswith('.html')]
    if not html_files:
        print(f"⚠️ No hay archivos .html en la carpeta: /{CONFIG['paths']['sessions_dir']}/{session_name}/input/")
        return

    print(f"\n🔍 Escaneando historial de cambios en /{CONFIG['paths']['sessions_dir']}/{session_name}/input/...\n")

    to_render = []
    already_done = []
    video_ext = CONFIG['ffmpeg'].get('extension', 'webm')

    for html_file in html_files:
        full_html_path = os.path.join(input_path, html_file)
        info = extract_animation_info(full_html_path)

        if not info:
            print(f"⚠️ Omite `{html_file}`: Falta el tag <meta name=\"animation-id\" content=\"...\"> o error al leer")
            continue

        base_id = info['base_id']
        versioned_id = info['versioned_id']
        expected_video_path = os.path.join(output_path, f"{versioned_id}.{video_ext}")

        if os.path.exists(expected_video_path):
            already_done.append((versioned_id, html_file))
        else:
            to_render.append((info, html_file, full_html_path, expected_video_path))

    print(f"✅ RENDERIZADOS Y SIN CAMBIOS ({len(already_done)}):")
    for v_id, file in already_done:
        print(f"   • [{v_id}.{video_ext}] <- ({file})")

    print(f"\n⏳ NUEVAS VERSIONES PENDIENTES ({len(to_render)}):")
    for info, file, _, _ in to_render:
        v_id = info['versioned_id']
        print(f"   • [{v_id}.{video_ext}] <- ({file})")

    if not to_render:
        print("\n🎉 ¡Todos los HTMLs de esta sesión están al día!")
        return

    print("\n🚀 Iniciando renderizado...")

    from playwright.sync_api import sync_playwright
    scale_factor = CONFIG.get('capture', {}).get('scale_factor', 1.0)
    capture_viewport = {
        "width": int(CONFIG['viewport']['width'] * scale_factor),
        "height": int(CONFIG['viewport']['height'] * scale_factor),
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport=capture_viewport)
        page = context.new_page()

        for i, (info, file, html_path, output_video_path) in enumerate(to_render):
            v_id = info['versioned_id']
            print(f"\n▶ Procesando [{v_id}] desde {file}...")
            render_html_to_video(page, html_path, output_video_path, info, temp_path)
            print(f"✅ Guardado en: /{CONFIG['paths']['sessions_dir']}/{session_name}/output/{v_id}.{video_ext}")

            # Reinicia el contexto cada 10 renders para evitar fugas de memoria
            if (i + 1) % 10 == 0 and (i + 1) < len(to_render):
                page.close()
                context.close()
                context = browser.new_context(viewport=capture_viewport)
                page = context.new_page()

        browser.close()

    print(f"\n✨ ¡Proceso completado! Archivos listos en /{CONFIG['paths']['sessions_dir']}/{session_name}/output/")


if __name__ == '__main__':
    main()
