"""Muestra puntajes para elegir UMBRAL. Usá preguntas que NO estén en preguntas.json."""
from app import buscar

PRUEBAS = ["cuantas inasistencias puedo tener", "nesecito un certificado de examen",   # deben responder
           "cuanto sale una pizza", "quien gano el partido"]                          # deben rechazarse
for p in PRUEBAS:
    puntaje, doc = buscar(p)
    print(f"{puntaje:.2f}  {p}  ->  {doc['respuesta'][:70] if doc else '-'}")
