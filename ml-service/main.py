from typing import List, Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
from service import ml_service_instance

app = FastAPI(title="FDA SafeWatch Decision Tree Analytics", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
class ComplaintInput(BaseModel):
    id: Optional[str] = None; _id: Optional[str] = None; category: Optional[str] = "other"
    description: str = Field(default="", max_length=10000); district: Optional[str] = ""
    status: Optional[str] = ""; createdAt: Optional[str] = None
class BatchRequest(BaseModel): complaints: List[ComplaintInput]
@app.get("/health")
def health(): return {"status": "ok", "ready_models": list(ml_service_instance.models), "random_forest_ready": ml_service_instance.rf_model is not None}
@app.get("/metrics")
def metrics(): return ml_service_instance.manifest
@app.post("/analytics")
def analytics(request: BatchRequest): return ml_service_instance.analytics([item.model_dump() for item in request.complaints])
if __name__ == "__main__": uvicorn.run("main:app", host="0.0.0.0", port=8000)
