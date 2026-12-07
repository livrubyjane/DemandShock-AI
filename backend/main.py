"""DemandShock AI - FastAPI backend. Run: uvicorn backend.main:app --port 8000

The model/feature artifacts are loaded ONCE at startup (lifespan). Nothing is trained per request.
ALL DATA IS SIMULATED.
"""
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional
from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from ml.inference import DemandService, ServiceError
from . import schemas as S


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.svc = DemandService()
    yield


app = FastAPI(title="DemandShock AI API", version="1.0.0", lifespan=lifespan,
              description="Explainable demand forecasting and shock monitoring on a SIMULATED Indian retail dataset.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000",
                                                  "http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ServiceError)
async def service_error_handler(_: Request, exc: ServiceError):
    return JSONResponse(status_code=exc.status, content={"detail": str(exc)})


def svc(request: Request) -> DemandService:
    return request.app.state.svc


@app.get("/health", response_model=S.HealthResponse)
def health(request: Request):
    return svc(request).health()


@app.get("/metadata", response_model=S.MetadataResponse)
def metadata(request: Request):
    return svc(request).metadata()


@app.post("/predict", response_model=S.PredictResponse)
def predict(body: S.PredictRequest, request: Request):
    return svc(request).predict(body.item_id, body.store_id, body.target_date)


@app.post("/explain", response_model=S.ExplainResponse)
def explain(body: S.ExplainRequest, request: Request):
    return svc(request).explain(body.item_id, body.store_id, body.target_date, body.top_k)


@app.get("/explain/global", response_model=S.GlobalImportanceResponse)
def explain_global(request: Request, top_k: int = Query(15, ge=1, le=56)):
    return svc(request).global_importance(top_k)


@app.get("/alerts", response_model=S.AlertsResponse)
def alerts(request: Request, store_id: Optional[str] = None, category: Optional[str] = None,
           shock_label: Optional[S.ShockLabel] = None, target_date: Optional[date] = None,
           limit: int = Query(200, ge=1, le=1000)):
    return svc(request).alerts(target_date, store_id or None, category or None, shock_label, limit)


@app.get("/history", response_model=S.HistoryResponse)
def history(request: Request, item_id: str, store_id: str, start_date: date, end_date: date):
    return svc(request).history(item_id, store_id, start_date, end_date)


@app.get("/highlights")
def highlights(request: Request):
    return svc(request).highlights()


@app.get("/aggregate", response_model=S.AggregateResponse)
def aggregate(request: Request, store_id: Optional[str] = None, domain: Optional[str] = None,
              start_date: Optional[date] = None, end_date: Optional[date] = None):
    return svc(request).aggregate(store_id or None, domain or None, start_date, end_date)


@app.post("/what-if", response_model=S.WhatIfResponse)
def what_if(body: S.WhatIfRequest, request: Request):
    o = {k: v for k, v in body.overrides.model_dump().items() if v is not None}
    return svc(request).what_if(body.item_id, body.store_id, body.target_date, o)
