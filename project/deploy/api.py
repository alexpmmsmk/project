"""API REST. Clave solo en variable de entorno PIXELBRIDGE_API_KEY."""
import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from serving import predict

app = FastAPI(title="PixelBridge Games", description="Predicción orientativa de ventas")


class Juego(BaseModel):
    Genre: str
    Platform: str
    Year_of_Release: int


@app.post("/predict")
def predecir(juego: Juego, x_api_key: str | None = Header(default=None)):
    clave = os.getenv("PIXELBRIDGE_API_KEY")
    if not clave:
        raise HTTPException(503, "Falta configurar PIXELBRIDGE_API_KEY en el servidor")
    if x_api_key != clave:
        raise HTTPException(401, "Clave de acceso incorrecta o ausente")
    try:
        return {"ventas_estimadas_millones": predict(juego.model_dump())}
    except ValueError as e:
        raise HTTPException(422, str(e))
