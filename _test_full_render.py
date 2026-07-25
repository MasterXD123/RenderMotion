import sys, os, glob, subprocess, json
from PIL import Image
import numpy as np

os.chdir(r'C:\Users\user\Desktop\DOSIS-20260722T211004Z-1-001\mi_proyecto_animaciones')

with open('config.json', 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)

SESSIONS_DIR = os.path.join(os.getcwd(), CONFIG['paths']['sessions_dir'])
VIDEOS_DIR = os.path.join(os.getcwd(), CONFIG['paths']['videos_dir'])
TEMP_FRAMES_DIR = os.path.join(os.getcwd(), CONFIG['paths']['temp_frames_dir'])
session_name = 'pack_tiktok_01'
video_session_path = os.path.join(VIDEOS_DIR, session_name)
os.makedirs(video_session_path, exist_ok=True)

html_file = 'reloj_reversa.html'
full_html_path = os.path.join(SESSIONS_DIR, session_name, html_file)

fps = CONFIG['fps']
duration = CONFIG['duration_seconds']
total_frames = int(duration * fps)

sf = CONFIG.get('capture', {}).get('scale_factor', 1.0)
cap = {'width': int(CONFIG['viewport']['width'] * sf), 'height': int(CONFIG['viewport']['height'] * sf)}
print(f'Viewport: {cap}, Frames: {total_frames}')

os.makedirs(TEMP_FRAMES_DIR, exist_ok=True)
for f in glob.glob(os.path.join(TEMP_FRAMES_DIR, '*.png')):
    os.remove(f)

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport=cap)
    page = context.new_page()
    # Normalizar ruta para Windows
    normalized_path = os.path.abspath(full_html_path).replace('\\', '/')
    if not normalized_path.startswith('/'):
        normalized_path = '/' + normalized_path
    
    page.goto('file://' + normalized_path)
    page.wait_for_load_state('load', timeout=10000)
    page.evaluate('() => { if (window.gsap) gsap.ticker.tick(); }')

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
        fp = os.path.join(TEMP_FRAMES_DIR, f'frame_{frame:04d}.png')
        page.screenshot(path=fp, omit_background=True)

    browser.close()

print(f'Frames capturados: {total_frames}')

# Verify frame 0 has transparent pixels
img = Image.open(os.path.join(TEMP_FRAMES_DIR, 'frame_0000.png'))
print(f'Frame 0 - Mode: {img.mode}, Size: {img.size}')
arr = np.array(img)
alpha = arr[:,:,3]
trans = int((alpha==0).sum())
print(f'Frame 0 - Alpha mean: {alpha.mean():.1f}, Transparent: {trans}/{alpha.size}')

# Verify frame 60 (t=2s) also has transparency and is different
img2 = Image.open(os.path.join(TEMP_FRAMES_DIR, 'frame_0060.png'))
arr2 = np.array(img2)
print(f'Frame 60 - Alpha mean: {arr2[:,:,3].mean():.1f}')
diff = np.abs(arr.astype(int) - arr2.astype(int)).max()
print(f'Max pixel diff between frame 0 and 60: {diff}')

# Encode to MOV with PNG codec
output_mov = os.path.join(video_session_path, 'reloj_reversa_v_979827.mov')
ffmpeg_cmd = [
    'ffmpeg', '-y',
    '-framerate', str(fps),
    '-i', os.path.join(TEMP_FRAMES_DIR, 'frame_%04d.png'),
    '-c:v', 'png',
    '-pix_fmt', 'rgba',
    output_mov
]
print('Encoding MOV...')
result = subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300)
if result.returncode != 0:
    err = result.stderr.decode(errors='ignore')[-300:]
    print(f'ffmpeg error: {err}')
else:
    fsize = os.path.getsize(output_mov)
    print(f'MOV saved: {output_mov} ({fsize/1024:.0f} KB)')

# Verify MOV alpha
check = subprocess.run([
    'ffmpeg', '-y', '-i', output_mov, '-vframes', '1', '-update', '1',
    os.path.join(TEMP_FRAMES_DIR, '_verify.png')
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
img3 = Image.open(os.path.join(TEMP_FRAMES_DIR, '_verify.png'))
print(f'MOV verify - Mode: {img3.mode}, Size: {img3.size}')
arr3 = np.array(img3)
a3 = arr3[:,:,3]
print(f'MOV alpha - min:{a3.min()} max:{a3.max()} mean:{a3.mean():.1f}')
trans3 = int((a3==0).sum())
print(f'Transparent: {trans3}/{a3.size} ({100*trans3/a3.size:.1f}%)')

# Cleanup
for f in glob.glob(os.path.join(TEMP_FRAMES_DIR, '*.png')):
    os.remove(f)
if os.path.exists(TEMP_FRAMES_DIR):
    os.rmdir(TEMP_FRAMES_DIR)

print('Done!')
