"""Predicción común para CSV y API. Ejecutar desde la raíz del repositorio."""
from pathlib import Path
import argparse
import json
import joblib
import pandas as pd
import sklearn

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
TARJETA = json.loads((BASE / "model_card.json").read_text(encoding="utf-8"))
MODELO = joblib.load(ROOT / "model.joblib")

for nombre, actual in [('scikit-learn', sklearn.__version__),
                       ('pandas', pd.__version__), ('joblib', joblib.__version__)]:
    if TARJETA['versiones'][nombre] != actual:
        print(f'AVISO: versión de {nombre} diferente de la usada al entrenar.')


def predict(peticion):
    """Devuelve las ventas previstas en millones de copias; valida las tres entradas."""
    genero = peticion.get("Genre")
    plataforma = peticion.get("Platform")
    anio = peticion.get("Year_of_Release")
    if genero not in TARJETA["generos"]:
        raise ValueError("Género desconocido")
    if plataforma not in TARJETA["plataformas"]:
        raise ValueError("Plataforma desconocida")
    if type(anio) is not int or not TARJETA["anio_minimo"] <= anio <= TARJETA["anio_maximo"]:
        raise ValueError("Año fuera del intervalo histórico (1980-2020)")
    fila = pd.DataFrame([{"Genre": genero, "Platform": plataforma, "Year_of_Release": anio}])
    # No se anuncian ventas negativas.
    return max(0.0, float(MODELO.predict(fila)[0]))


def lote(entrada, salida):
    datos = pd.read_csv(entrada)
    columnas = TARJETA["columnas"]
    if any(c not in datos.columns for c in columnas):
        raise ValueError("El CSV debe tener las columnas: " + ", ".join(columnas))
    if not 1 <= len(datos) <= 1000:
        raise ValueError("El CSV debe tener entre 1 y 1000 filas")
    datos["prediccion_millones"] = [predict(fila.to_dict()) for _, fila in datos.iterrows()]
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    datos.to_csv(salida, index=False)
    return datos


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Estimación de ventas por CSV")
    p.add_argument("--batch", required=True, help="CSV con videojuegos")
    p.add_argument("--out", required=True, help="CSV donde guardar el resultado")
    args = p.parse_args()
    r = lote(args.batch, args.out)
    print(f"Listo: {len(r)} predicciones guardadas en {args.out}")
