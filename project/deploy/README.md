# Entrega 3B — Puesta en marcha de PixelBridge Games

**Autor:** Alex Porras Martinez  
**Modelo:** Regresión lineal.  
**Estado:** funciona en local. El servicio no se ha publicado en una nube.

## 0. Resumen

El responsable de publicaciones de PixelBridge Games puede consultar una estimación de ventas de un juego antes de estudiarlo en detalle. He preparado dos formas de hacerlo: un **proceso por CSV (batch)** para varias propuestas y una **API** para preguntar por una propuesta concreta. Ambos usan el mismo `model.joblib` y la misma función `predict()` de `serving.py`. La ejecución local no tiene cuota de alojamiento, aunque necesita un ordenador encendido. Su mayor limitación es que se entrenó con videojuegos históricos y no se deben tomar decisiones de inversión con esta cifra solamente.

## 1. Quién lo utiliza y cuándo

El usuario es el responsable de publicaciones de una empresa ficticia. Cuando recibe varias propuestas, puede preparar un CSV con el género, la plataforma y el año de lanzamiento y obtener una lista de estimaciones. Eso permite ordenar ideas para revisarlas, no elegir directamente cuál se financiará. El proceso por CSV sirve para comparar varios juegos a la vez. La API ofrece respuestas individuales cuando se necesita consultar un juego sin abrir el notebook. No he añadido una aplicación con pantalla porque el CSV y la API son suficientes para consultar las predicciones.

## 2. Qué se envía y qué se recibe

El usuario conoce antes de publicar el juego el género (`Genre`), la plataforma (`Platform`) y el año previsto (`Year_of_Release`). No necesitamos buscar otros datos ni guardar `lookup.parquet`, porque no dependemos de información que aparezca después de publicar el juego. La salida es `ventas_estimadas_millones`: una cantidad estimada de millones de copias, nunca euros ni beneficios. Si la regresión calcula una cifra negativa, se muestra cero, igual que en el notebook. Compruebo que el género y la plataforma existan en los datos antiguos y que el año esté entre 1980 y 2020. Si falta algún dato o no lo reconoce, devuelve un error.

**Petición de ejemplo a la API:**

```json
{"Genre":"Shooter","Platform":"PS3","Year_of_Release":2014}
```

**Respuesta:** un JSON con `ventas_estimadas_millones` y el número que devuelve el modelo entrenado. El resultado depende del modelo guardado y se calcula al hacer la consulta.

## 3. Archivos y cómo ejecutarlos

`model.joblib` guarda el modelo completo. `model_card.json` contiene información de su origen, precisión, entradas y versiones. `serving.py` valida datos, hace las predicciones y puede procesar un CSV. `api.py` recibe peticiones por HTTP y usa esa misma función. `sample_requests.csv` contiene doce solicitudes que se pueden repetir. `notebook_predictions.csv` recoge lo calculado en el notebook, y `comprobar.py` verifica que las respuestas coincidan.

Primero hay que abrir en VS Code la carpeta del repositorio, donde está `requirements.txt`, y ejecutar **Run All** en `project/project-evaluation.ipynb`. Los notebooks buscan el CSV dentro del proyecto sin usar rutas personales. Esto vuelve a guardar el modelo con las bibliotecas del ordenador utilizado. Si también se ejecuta `project-model.ipynb`, hay que hacerlo antes que `project-evaluation.ipynb`, porque ambos guardan `model.joblib` y la entrega 3 debe ser la última que se guarde. Después, desde la carpeta principal del repositorio, ejecutar:

```powershell
python -m pip install -r requirements.txt
python project/deploy/serving.py --batch project/deploy/sample_requests.csv --out project/deploy/predicciones_lote.csv
python project/deploy/comprobar.py
```

Para abrir la API en nuestro propio equipo:

```powershell
$env:PIXELBRIDGE_API_KEY = "una-clave-privada-de-prueba"
python -m uvicorn api:app --app-dir project/deploy --host 127.0.0.1 --port 8000
```

Desde el navegador se puede abrir `http://127.0.0.1:8000/docs`. En **POST /predict** hay que añadir el encabezado `X-API-Key` con la clave anterior y enviar los tres campos. No se debe subir la clave a GitHub.

## 4. Prueba de funcionamiento

El notebook genera doce estimaciones de referencia. El proceso batch lee las mismas doce filas y guarda las predicciones en CSV. `comprobar.py` llama también a la API sin publicarla en Internet y compara las doce respuestas con las del notebook. Compruebo que no haya diferencias en las predicciones (salvo posibles redondeos muy pequeños). Las peticiones incorrectas también se comprueban automáticamente.

| Petición incorrecta | Respuesta esperada |
|---|---|
| Falta la clave | 401 |
| Clave incorrecta | 401 |
| Falta el género | 422 |
| Plataforma desconocida | 422 |
| Año 2030, fuera del periodo permitido | 422 |

Con esto compruebo que el CSV y la API usan el mismo modelo. Si se cambia el modelo, las nuevas predicciones deben volver a generarse y verificarse.

## 5. Seguridad y protección de datos

| Riesgo | Qué hacemos |
|---|---|
| Alguien consulta la API sin permiso | Se exige una clave guardada en la variable de entorno `PIXELBRIDGE_API_KEY`. |
| Campos incorrectos o incompletos | La API devuelve 422 y no calcula una predicción. |
| Exposición accidental a Internet | En la demostración se usa `127.0.0.1`, accesible solo desde el equipo. |
| Copiar un modelo no fiable | Solo cargamos nuestro propio `model.joblib`. |
| Una estimación equivocada | La documentación deja claro que la estimación es orientativa; la decisión final es humana. |

Los datos usados son ventas de videojuegos, no fichas de clientes ni historiales personales. Por ello, este ejemplo no necesita recopilar datos identificativos ni conservar peticiones individuales. Si en un futuro se almacenaran direcciones IP u otros datos personales, habría que cumplir el RGPD, limitar accesos, fijar un plazo de conservación y explicar su finalidad. En local no guardamos mensajes completos de los usuarios; los archivos de salida contienen únicamente los campos del CSV y las estimaciones. La API no incorpora un límite de peticiones, por lo que para publicarla habría que añadirlo y utilizar HTTPS.

## 6. Nube y coste

Para demostrar el trabajo **no es necesario contratar un servicio en Internet**: el batch y la API funcionan en Windows con Python. El coste externo de este modo es aproximadamente **0 € mensuales**, sin contar ordenador y electricidad. Para comparar alternativas, supongo un uso pequeño: **20 ejecuciones batch y 100 consultas individuales al mes**, archivos de 12 juegos y menos de un minuto por ejecución, con 512 MB de RAM y región europea si existe. No se contrata una base de datos ni almacenamiento adicional.

| Proveedor y servicio | Coste mensual orientativo | Limitación |
|---|---:|---|
| Render, Web Service Free (API) | 0 € si se respetan los límites del plan gratuito | Se suspende tras inactividad y no es para producción. |
| Google Cloud Run, uso bajo dentro del nivel gratuito (API) | 0 € estimados si se cumplen sus cuotas gratuitas | Requiere configurar una cuenta, permisos y supervisar consumo. |

El batch se ejecutaría en el ordenador del responsable, sin coste de alojamiento separado. Las cantidades de la tabla son estimaciones hechas a partir de los límites gratuitos publicados, **no son un presupuesto emitido por la calculadora de Google Cloud**. Se pueden contrastar con [la calculadora de Google Cloud](https://cloud.google.com/products/calculator) y los [precios de Cloud Run](https://cloud.google.com/run/pricing). Para Render consulté el [plan gratuito](https://render.com/docs/free) y sus [precios](https://render.com/pricing). De momento lo mantengo en local para evitar gastos y facilitar las pruebas.

## 7. Arquitectura actual

```mermaid
flowchart LR
    A[CSV Kaggle] --> B[Notebook: limpieza y evaluación]
    B --> C[model.joblib]
    B --> D[model_card.json]
    C --> E[serving.py: predict]
    D --> E
    E --> F[Batch: CSV de salida]
    E --> G[API local: consulta individual]
    F --> H[Responsable de publicaciones]
    G --> H
    G -. Futuro .-> I[Servicio en nube]
```

**Ya funciona:** la lectura de CSV, comparación de tres familias, modelo guardado, batch y API local. **Planificado:** publicar la API en una nube y comprobar allí la seguridad y la disponibilidad. El responsable no necesita ejecutar el entrenamiento para usar el modelo; solo debe disponer del archivo guardado y de los campos que exige la petición.

## 8. Límites y próximos pasos

La base de datos es antigua y se compone sobre todo de juegos publicados hasta 2016. Una predicción para una consola nueva o un lanzamiento actual no sería fiable aunque el código funcionase. Además, las ventas acumuladas no se refieren a un mismo número de meses desde el lanzamiento, y un videojuego puede convertirse en un éxito inesperado. En la prueba final, el MAE del modelo es **0,481 millones** de copias y el de la regla por género **0,348 millones**. Por tanto, en esta muestra el método nuevo es **peor** que el sencillo en error medio, y no conviene prometer un beneficio económico.

Si la API deja de funcionar, la empresa puede consultar las ventas históricas por género y posponer la comparación automatizada. En la lección 11 convendría controlar si aparecen nuevos géneros o plataformas, si las peticiones fallan y si el error aumenta con datos nuevos. Antes de usar el sistema para decidir presupuestos reales, harían falta datos recientes y variables como el coste y la publicidad.

## 9. Referencias

Naeem, I. M. (s. f.). *Video Game Sales Dataset Updated - Extra Feat*. Kaggle. https://www.kaggle.com/datasets/ibriiee/video-games-sales-dataset-2022-updated-extra-feat

Scikit-learn developers. (s. f.). *Pipeline*. Scikit-learn. https://scikit-learn.org/stable/modules/compose.html

FastAPI. (s. f.). *Tutorial — User guide*. https://fastapi.tiangolo.com/tutorial/

Render. (s. f.). *Deploy for Free*. https://render.com/docs/free

Google Cloud. (s. f.). *Cloud Run pricing*. https://cloud.google.com/run/pricing

Google Cloud. (s. f.). *Pricing calculator*. https://cloud.google.com/products/calculator

Agencia Española de Protección de Datos. (s. f.). *Normativa*. https://www.aepd.es/
