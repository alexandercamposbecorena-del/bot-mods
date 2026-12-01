from flask import Flask
import threading
import time
import tracker_mods

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot activo"  # Esta es la respuesta que UptimeRobot verá

def iniciar_bot():
    # Este es el bucle de tu bot original, que se ejecuta en segundo plano
    while True:
        historial = tracker_mods.cargar_historial()
        tracker_mods.revisar_modrinth(historial)
        tracker_mods.revisar_curseforge(historial)
        tracker_mods.guardar_historial(historial)
        time.sleep(tracker_mods.INTERVALO_REVISION)

if __name__ == "__main__":
    # Arrancamos el bot en un hilo separado para que no bloquee el servidor web
    threading.Thread(target=iniciar_bot).start()
    # Arrancamos el servidor web de Flask en el puerto que Render espera
    app.run(host='0.0.0.0', port=10000)
