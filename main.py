from flask import Flask
import threading
import time
import tracker_mods
from flask import Flask

# Creamos un pequeño servidor web
app = Flask(__name__)

@app.route('/')
def home():
    return "¡El bot está despierto!"

def iniciar_bot():
    # Este es el bucle de tu bot original
    while True:
        historial = tracker_mods.cargar_historial()
        tracker_mods.revisar_modrinth(historial)
        tracker_mods.revisar_curseforge(historial)
        tracker_mods.guardar_historial(historial)
        time.sleep(tracker_mods.INTERVALO_REVISION)

if __name__ == "__main__":
    # Arrancamos el bot en un hilo (en segundo plano)
    threading.Thread(target=iniciar_bot).start()
    # Arrancamos el servidor web para que Koyeb esté feliz
    app.run(host='0.0.0.0', port=8000)