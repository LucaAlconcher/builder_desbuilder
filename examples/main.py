from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import uvicorn
# Importamos el módulo completo para evitar confusiones
import dji_wpml_desbuilder
import dji_wpml_merge

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AssetRequest(BaseModel):
    activos: List[str]
    nombre_base: str

@app.post("/clean")
async def clean_endpoint(data: AssetRequest):
    print(f"🚀 Iniciando limpieza para: {data.activos}")
    
    # Llamamos a la función y capturamos el return real
    cantidad = dji_wpml_desbuilder.run_cleaner(data.activos)
    
    return {
        "status": "ok", 
        "total_rutas": cantidad
    }


@app.post("/merge")
async def merge_endpoint(data: AssetRequest):
    print(f"📥 Solicitud de unión para: {data.activos}")
    print(f"🏷️ Nombre base: {data.nombre_base}")
    
    # EL CAMBIO ESTÁ AQUÍ: Agrega data.nombre_base como segundo argumento
    total = dji_wpml_merge.run_dock_merger(data.activos, data.nombre_base)
    
    return {"status": "ok", "total_docks": total}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)