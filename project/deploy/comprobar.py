"""Prueba del proceso batch y de la API sin abrir un servidor en Internet."""
import os
import secrets
from pathlib import Path
import pandas as pd
from fastapi.testclient import TestClient
from serving import lote

os.environ["PIXELBRIDGE_API_KEY"] = secrets.token_urlsafe(24)
from api import app

CARPETA = Path(__file__).resolve().parent
peticiones = pd.read_csv(CARPETA / "sample_requests.csv")
referencia = pd.read_csv(CARPETA / "notebook_predictions.csv")
resultado = lote(CARPETA / "sample_requests.csv", CARPETA / "predicciones_lote.csv")
assert abs(resultado["prediccion_millones"] - referencia["prediccion_millones"]).max() < 1e-10

cliente = TestClient(app)
for _, fila in peticiones.iterrows():
    r = cliente.post("/predict", headers={"X-API-Key": os.environ["PIXELBRIDGE_API_KEY"]}, json=fila.to_dict())
    assert r.status_code == 200, r.text
    esperado = referencia.loc[_ , "prediccion_millones"]
    assert abs(r.json()["ventas_estimadas_millones"] - esperado) < 1e-10

base = peticiones.iloc[0].to_dict()
headers = {"X-API-Key": os.environ["PIXELBRIDGE_API_KEY"]}
pruebas = [
 ("Sin clave", base, {}, 401),
 ("Clave incorrecta", base, {"X-API-Key": "otra"}, 401),
 ("Sin género", {k:v for k,v in base.items() if k != "Genre"}, headers, 422),
 ("Plataforma desconocida", {**base, "Platform": "CONSOLA_DESCONOCIDA"}, headers, 422),
 ("Año fuera de rango", {**base, "Year_of_Release": 2030}, headers, 422),
]
for nombre,datos,cabeceras,codigo in pruebas:
    respuesta=cliente.post("/predict",headers=cabeceras,json=datos)
    assert respuesta.status_code == codigo, (nombre,respuesta.status_code)
    print(nombre, "→", respuesta.status_code)

print("OK: 12 predicciones idénticas entre notebook, CSV y API; 5 solicitudes incorrectas rechazadas.")
