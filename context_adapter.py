#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Adaptador de Menú Contextual para RenderMotion (context_adapter.py)
Actúa como puente desacoplado entre el sistema operativo y el núcleo.
Soporta encolamiento de múltiples archivos seleccionados para procesarlos
secuencialmente en una sola ventana de terminal utilizando un bloqueo físico y PIDs.
"""

import os
import sys
import subprocess
import traceback
import time
import ctypes

# Asegurar soporte UTF-8 en consolas Windows
if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCK_DIR = os.path.join(BASE_DIR, "render_lock")
QLOCK_DIR = os.path.join(BASE_DIR, "queue_lock")
QUEUE_FILE = os.path.join(BASE_DIR, "queue_pending.txt")
PID_FILE = os.path.join(BASE_DIR, "worker.pid")

def is_pid_running(pid):
    """ Verifica si un PID de Windows sigue activo """
    if pid <= 0:
        return False
    PROCESS_QUERY_INFORMATION = 0x0400
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
    if handle:
        kernel32.CloseHandle(handle)
        return True
    return False

def get_active_worker_pid():
    """ Retorna el PID del Worker activo, o None si no hay ninguno o ya terminó """
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            if is_pid_running(pid):
                return pid
        except Exception:
            pass
    return None

def acquire_qlock():
    """ Adquiere el bloqueo de lectura/escritura del archivo de cola """
    while True:
        try:
            os.mkdir(QLOCK_DIR)
            return True
        except FileExistsError:
            try:
                mtime = os.path.getmtime(QLOCK_DIR)
                if time.time() - mtime > 3.0:
                    os.rmdir(QLOCK_DIR)
                    continue
            except Exception:
                pass
            time.sleep(0.05)

def release_qlock():
    """ Libera el bloqueo de la cola """
    try:
        os.rmdir(QLOCK_DIR)
    except Exception:
        pass

def append_to_queue(path):
    """ Agrega de forma segura y atómica una ruta al archivo de cola """
    acquire_qlock()
    try:
        existing = []
        if os.path.exists(QUEUE_FILE):
            with open(QUEUE_FILE, "r", encoding="utf-8") as f:
                existing = [line.strip() for line in f.read().splitlines() if line.strip()]
        
        normalized_path = os.path.abspath(path)
        if normalized_path not in existing:
            with open(QUEUE_FILE, "a", encoding="utf-8") as f:
                f.write(normalized_path + "\n")
    finally:
        release_qlock()

def clean_orphaned_locks():
    """ Limpia carpetas de bloqueo y archivos si no hay ningún proceso activo """
    for path in [LOCK_DIR, QLOCK_DIR]:
        try:
            if os.path.exists(path):
                os.rmdir(path)
        except Exception:
            pass
    try:
        if os.path.exists(QUEUE_FILE):
            os.remove(QUEUE_FILE)
    except Exception:
        pass
    try:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
    except Exception:
        pass

def main():
    if len(sys.argv) < 2:
        print("[ERROR] No se proporcionó ninguna ruta para procesar.")
        sys.exit(1)
        
    target_path = os.path.abspath(sys.argv[1])
    
    # 1. Comprobar si hay un Worker activo y limpiar si quedó huérfano
    active_worker_pid = get_active_worker_pid()
    if active_worker_pid is None:
        clean_orphaned_locks()
        
    # 2. Encolar la ruta actual en el archivo de texto
    append_to_queue(target_path)
    
    # 3. Intentar convertirse en la instancia de terminal principal (Worker)
    is_worker = False
    try:
        os.mkdir(LOCK_DIR)
        is_worker = True
        # Escribir nuestro PID para que otras instancias sepan que estamos activos
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        # Ya hay un Worker activo procesando la cola. 
        # Como ya encolamos nuestra ruta en el paso 2, cerramos esta terminal de inmediato.
        sys.exit(0)
        
    # --- CÓDIGO DEL WORKER PRINCIPAL ---
    print("==================================================================")
    print("           RenderMotion - Procesador por Lotes (Cola)             ")
    print("==================================================================")
    
    engine_path = os.path.join(BASE_DIR, "render_session.py")
    
    if not os.path.exists(engine_path):
        print(f"[ERROR] No se encontró el motor de renderizado en '{engine_path}'.")
        clean_orphaned_locks()
        sys.exit(1)
        
    try:
        # Ejecutar el motor principal pasándole el modo "queue"
        # El motor procesará todos los archivos que encuentre en queue_pending.txt de forma continua
        cmd = [sys.executable, engine_path, "--path", "queue"]
        subprocess.run(cmd, cwd=BASE_DIR)
            
    except Exception as e:
        print("\n[ERROR] Ocurrió un error inesperado:")
        traceback.print_exc()
        input("\nPresione Enter para salir...")
        
    finally:
        # Limpieza final de archivos de bloqueo
        clean_orphaned_locks()
        print("\n[OK] Cola de procesamiento vacía. Saliendo...")

if __name__ == "__main__":
    main()
