#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de Limpieza Total para RenderMotion (clean_all.py)
"""

import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def clean():
    print("==================================================================")
    print("          RenderMotion - Script de Limpieza Completa              ")
    print("==================================================================")
    
    # 1. Archivos temporales, colas y bloqueos
    to_delete = [
        os.path.join(BASE_DIR, "render_lock"),
        os.path.join(BASE_DIR, "queue_lock"),
        os.path.join(BASE_DIR, "temp_render"),
        os.path.join(BASE_DIR, "queue_pending.txt"),
        os.path.join(BASE_DIR, "worker.pid"),
    ]
    
    for path in to_delete:
        if os.path.exists(path):
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                print(f"[OK] Eliminado: {os.path.basename(path)}")
            except Exception as e:
                print(f"[ERROR] No se pudo eliminar {os.path.basename(path)}: {e}")
                
    # 2. Limpiar carpeta de sesiones (manteniendo .gitkeep)
    sessions_dir = os.path.join(BASE_DIR, "sesiones")
    if os.path.exists(sessions_dir):
        try:
            cleaned_any = False
            for item in os.listdir(sessions_dir):
                if item == ".gitkeep":
                    continue
                item_path = os.path.join(sessions_dir, item)
                if os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                else:
                    os.remove(item_path)
                cleaned_any = True
            if cleaned_any:
                print("[OK] Directorio de sesiones vaciado correctamente.")
        except Exception as e:
            print(f"[ERROR] Ocurrió un error al vaciar las sesiones: {e}")
            
    print("\n[OK] Limpieza de RenderMotion finalizada con éxito.")

if __name__ == "__main__":
    clean()
