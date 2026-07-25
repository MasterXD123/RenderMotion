#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de Instalación/Desinstalación del Menú Contextual de RenderMotion (setup_context_menu.py)
"""

import os
import sys
import winreg

# Configuración del menú
MENU_NAME = "Procesar con RenderMotion"
REG_KEYS = [
    # (Clave base, argumento de marcador de posición)
    (r"Software\Classes\*\shell\RenderMotion", "%1"),
    (r"Software\Classes\Directory\shell\RenderMotion", "%1"),
    (r"Software\Classes\Directory\Background\shell\RenderMotion", "%V")
]

def get_paths():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    adapter_path = os.path.join(base_dir, "context_adapter.py")
    icon_path = os.path.join(base_dir, "assets", "icon.ico")
    python_exe = sys.executable
    return adapter_path, icon_path, python_exe

def install():
    adapter_path, icon_path, python_exe = get_paths()
    
    if not os.path.exists(adapter_path):
        print(f"[ERROR] No se encontró el adaptador en '{adapter_path}'.")
        return False
        
    print("[*] Escribiendo entradas en el Registro de Windows...")
    
    try:
        for subkey_path, placeholder in REG_KEYS:
            # Crear o abrir la clave principal
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, subkey_path)
            # Nombre de la opción en el menú
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, MENU_NAME)
            
            # Asignar icono si existe
            if os.path.exists(icon_path):
                winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon_path)
                print(f"[INFO] Icono configurado para: {subkey_path.split('\\')[2]}")
            
            # Crear o abrir la subclave 'command'
            cmd_key = winreg.CreateKey(key, "command")
            command_str = f'"{python_exe}" "{adapter_path}" "{placeholder}"'
            winreg.SetValueEx(cmd_key, "", 0, winreg.REG_SZ, command_str)
            
            winreg.CloseKey(cmd_key)
            winreg.CloseKey(key)
            
        print("\n[OK] Instalación exitosa. La opción 'Procesar con RenderMotion' ahora está disponible en el menú contextual.")
        return True
    except Exception as e:
        print(f"[ERROR] Error al escribir en el Registro: {e}")
        return False

def delete_registry_key_recursive(key_root, subkey):
    try:
        # Abrir la clave principal para listar subclaves
        key = winreg.OpenKey(key_root, subkey, 0, winreg.KEY_ALL_ACCESS)
    except FileNotFoundError:
        # Si la clave no existe, ya está desinstalada
        return
        
    try:
        while True:
            # Listar la primera subclave disponible
            sub = winreg.EnumKey(key, 0)
            delete_registry_key_recursive(key, sub)
    except OSError:
        # No hay más subclaves
        pass
        
    winreg.CloseKey(key)
    winreg.DeleteKey(key_root, subkey)

def uninstall():
    print("[*] Removiendo entradas del Registro de Windows...")
    try:
        for subkey_path, _ in REG_KEYS:
            try:
                delete_registry_key_recursive(winreg.HKEY_CURRENT_USER, subkey_path)
                print(f"[INFO] Eliminada clave: {subkey_path}")
            except FileNotFoundError:
                # Ya fue eliminada
                pass
        print("\n[OK] Desinstalación exitosa. Se removieron todas las opciones del menú contextual.")
        return True
    except Exception as e:
        print(f"[ERROR] Error durante la desinstalación: {e}")
        return False

def main():
    print("==================================================================")
    print("         RenderMotion - Configuración de Menú Contextual          ")
    print("==================================================================")
    
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ["--install", "-i"]:
            install()
            return
        elif arg in ["--uninstall", "-u"]:
            uninstall()
            return
            
    print("1. Instalar la opción en el menú contextual (Clic Derecho)")
    print("2. Desinstalar la opción y limpiar el registro")
    print("3. Salir")
    
    try:
        choice = input("\nSeleccione una opción (1-3): ").strip()
        if choice == "1":
            install()
        elif choice == "2":
            uninstall()
        elif choice == "3":
            print("Saliendo...")
        else:
            print("Opción inválida.")
    except KeyboardInterrupt:
        print("\nCancelado por el usuario.")
        
    input("\nPresione Enter para salir...")

if __name__ == "__main__":
    main()
