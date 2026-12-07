import requests
import json
import time
import os
from datetime import datetime, timezone

# ==========================================
# CONFIGURACIÓN PRINCIPAL (PEGA TUS DATOS AQUÍ)
# ==========================================
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1576964260867612723/HxAbRSxSedX5CyV5fiDGwntKx-BHmgjdkCK6mZ2ZslO93eVxoIRTDyJxvcD9KvdZU_sk"
CURSEFORGE_API_KEY = "$2a$10$J3PRI2lUbRXtI9YofgqAdu0ocIEYkK40WLuKIbkVyfe1AEKFtuMAK"

# Metas de descargas para avisar
METAS_DESCARGAS = [1000, 100000]

# Antigüedad máxima del mod en días para considerarlo "en poco tiempo"
DIAS_MAXIMOS_ANTIGUEDAD = 28

# Intervalo entre cada revisión en segundos (1800 = 30 minutos)
INTERVALO_REVISION = 50

ARCHIVO_HISTORIAL = "historial_mods.json"

# ==========================================
# FUNCIONES DEL SISTEMA (NO TOCAR)
# ==========================================
def cargar_historial():
    if os.path.exists(ARCHIVO_HISTORIAL):
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def guardar_historial(historial):
    with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as f:
        json.dump(historial, f, indent=4)

def enviar_alerta_discord(plataforma, nombre, autor, descargas, meta, url, icono_url):
    color = 0x1BD96A if plataforma == "Modrinth" else 0xF16436
    
    embed = {
        "title": f"🔥 ¡Mod en tendencia en {plataforma}!",
        "description": f"**{nombre}** ha superado las **{meta:,}** descargas en poco tiempo.",
        "url": url,
        "color": color,
        "fields": [
            {"name": "Autor", "value": autor, "inline": True},
            {"name": "Descargas actuales", "value": f"{descargas:,}", "inline": True},
            {"name": "Plataforma", "value": plataforma, "inline": True}
        ],
        "thumbnail": {"url": icono_url} if icono_url else {},
        "footer": {"text": "Rastreador de Mods • Alerta automática"}
    }

    payload = {"embeds": [embed]}
    respuesta = requests.post(DISCORD_WEBHOOK_URL, json=payload)
    
    if respuesta.status_code == 204:
        print(f"[OK] Alerta enviada: {nombre} ({descargas} descargas en {plataforma})")
    else:
        print(f"[ERROR] No se pudo enviar a Discord (Código {respuesta.status_code}). Revisa tu URL.")

def revisar_modrinth(historial):
    # ✅ CAMBIO: Buscar por descargas (trending) y aumentar el límite a 100
    url = "https://api.modrinth.com/v2/search"
    params = {
        "facets": '[["project_type:mod"]]',
        "index": "downloads", # Busca los que más descargas están teniendo
        "limit": 100          # Trae 100 resultados en vez de 50
    }
    headers = {"User-Agent": "ModTrendTrackerBot/1.0"}
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        datos = resp.json()
        ahora = datetime.now(timezone.utc)
        
        for mod in datos.get("hits", []):
            mod_id = f"mr_{mod['project_id']}"
            descargas = mod["downloads"]
            fecha_creacion = datetime.fromisoformat(mod["date_created"].replace("Z", "+00:00"))
            dias_activo = (ahora - fecha_creacion).days
            
            if dias_activo <= DIAS_MAXIMOS_ANTIGUEDAD:
                verificar_metas(
                    historial=historial, mod_id=mod_id, plataforma="Modrinth",
                    nombre=mod["title"], autor=mod["author"], descargas=descargas,
                    url=f"https://modrinth.com{mod['slug']}", icono_url=mod.get("icon_url", "")
                )
    except Exception as e:
        print(f"[ERROR Modrinth] {e}")

def revisar_curseforge(historial):
    if not CURSEFORGE_API_KEY or CURSEFORGE_API_KEY == "$2a$10$J3PRI2lUbRXtI9YofgqAdu0ocIEYkK40WLuKIbkVyfe1AEKFtuMAK":
        return

    url = "https://api.curseforge.com/v1/mods/search"
    headers = {"Accept": "application/json", "x-api-key": CURSEFORGE_API_KEY}
    ahora = datetime.now(timezone.utc)

    # Vamos a revisar las primeras 4 páginas de resultados (50 mods por página = 200 mods)
    for pagina in range(4):
        params = {
            "gameId": 432,
            "classId": 6,
            "sortField": 1,       # 1 = Ordenar por fecha de creación (los más nuevos primero)
            "sortOrder": "desc",
            "pageSize": 50,       # La API permite un máximo de 50 por página
            "index": pagina * 50  # El índice para saltar a la siguiente página
        }
        
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15)
            resp.raise_for_status()
            datos = resp.json()
            
            for mod in datos.get("data", []):
                mod_id = f"cf_{mod['id']}"
                descargas = mod["downloadCount"]
                fecha_creacion = datetime.fromisoformat(mod["dateCreated"].replace("Z", "+00:00"))
                dias_activo = (ahora - fecha_creacion).days
                
                if dias_activo <= DIAS_MAXIMOS_ANTIGUEDAD:
                    autor = mod["authors"][0]["name"] if mod.get("authors") else "Desconocido"
                    icono = mod["logo"]["thumbnailUrl"] if mod.get("logo") else ""
                    
                    verificar_metas(
                        historial=historial, mod_id=mod_id, plataforma="CurseForge",
                        nombre=mod["name"], autor=autor, descargas=descargas,
                        url=mod["links"]["websiteUrl"], icono_url=icono
                    )
        except Exception as e:
            print(f"[ERROR CurseForge en página {pagina}] {e}")
            break # Si hay un error, detenemos el bucle para no saturar la API

def verificar_metas(historial, mod_id, plataforma, nombre, autor, descargas, url, icono_url):
    metas_alcanzadas = historial.get(mod_id, [])
    
    for meta in sorted(METAS_DESCARGAS):
        if descargas >= meta and meta not in metas_alcanzadas:
            enviar_alerta_discord(plataforma, nombre, autor, descargas, meta, url, icono_url)
            metas_alcanzadas.append(meta)
            historial[mod_id] = metas_alcanzadas

if __name__ == "__main__":
    print("Iniciando rastreador de mods populares...")
    while True:
        historial = cargar_historial()
        revisar_modrinth(historial)
        revisar_curseforge(historial)
        guardar_historial(historial)
        
        print(f"Revisión completada. Esperando {INTERVALO_REVISION // 60} minutos...")
        time.sleep(INTERVALO_REVISION)
