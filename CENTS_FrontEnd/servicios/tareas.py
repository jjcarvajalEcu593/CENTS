"""CENTS - Ejecuta trabajo lento (red, archivos) en un hilo sin congelar la interfaz."""
import threading

from kivy.clock import Clock


def ejecutar_async(funcion, al_terminar=None, al_error=None):
    """funcion() corre en segundo plano; al_terminar(resultado) / al_error(excepcion) corren en el hilo de la interfaz."""
    def trabajo():
        try:
            resultado = funcion()
        except Exception as e:
            if al_error:
                Clock.schedule_once(lambda dt, err=e: al_error(err), 0)
            return
        if al_terminar:
            Clock.schedule_once(lambda dt: al_terminar(resultado), 0)
    threading.Thread(target=trabajo, daemon=True).start()
