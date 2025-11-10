import os
import re
from io import BytesIO
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from .database import Base, engine, SessionLocal
from . import models, schemas, crud
from .utils import parse_header_from_filename, normalize_columns, melt_timeseries

# 初始化表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Boston Bioprocess Timeseries App", version="1.0.0")

origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload", response_model=schemas.UploadResponse)
async def upload_csv(
    file: UploadFile = File(...),
    pump1_choice: str = Form(..., description="Glucose 或 Glycerol"),
    pump2_choice: str = Form(..., description="Base 或 Acid"),
):
    if pump1_choice not in ["Glucose", "Glycerol"]:
        raise HTTPException(status_code=400, detail="pump1_choice must be Glucose or Glycerol")
    if pump2_choice not in ["Base", "Acid"]:
        raise HTTPException(status_code=400, detail="pump2_choice must be Base or Acid")

    content = await file.read()
    try:
        # 文件带 BOM，实际表头在第 2 行
        df = pd.read_csv(BytesIO(content), header=1, encoding="utf-8-sig")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSV: {e}")

    df = normalize_columns(df)

    # 先从文件名严格解析
    client_from_name, run_from_name = parse_header_from_filename(file.filename)

    # 若文件名解析失败，再从首列列名做兜底；且不覆盖已成功解析的值
    if (not client_from_name or not run_from_name) and len(df.columns) > 0:
        try:
            hdr = str(df.columns[0])
            parts = hdr.replace(",", " ").replace(":", " ").split("_")
            for p in parts:
                p = p.strip()
                if not client_from_name and p.startswith("Client") and len(p) > len("Client"):
                    client_from_name = p[len("Client"):]
                if not run_from_name and re.fullmatch(r"R\d+", p):
                    run_from_name = p
        except Exception:
            pass

    if not client_from_name or not run_from_name:
        raise HTTPException(status_code=400, detail="Unable to infer Client or RunID from file name/header.")

    try:
        tidy = melt_timeseries(df, pump1_name=pump1_choice, pump2_name=pump2_choice)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to transform CSV: {e}")

    # 写入数据库
    with SessionLocal() as session:
        crud.upsert_run(session, run_id=run_from_name, client_name=client_from_name)
        crud.bulk_insert_timeseries(session, run_id=run_from_name, tidy_rows=tidy)
        session.commit()

    params = sorted(tidy["parameter"].unique().tolist())
    return {"run_id": run_from_name, "client_name": client_from_name, "parameters": params}

@app.get("/runs/{run_id}/data", response_model=schemas.RunDataResponse)
def get_run_data(run_id: str):
    with SessionLocal() as session:
        run = session.query(models.RunClient).filter(models.RunClient.run_id == run_id).one_or_none()
        if run is None:
            raise HTTPException(status_code=404, detail="Run not found")
        q = (
            session.query(models.RunTimeSeriesData)
            .filter(models.RunTimeSeriesData.run_id == run_id)
            .order_by(models.RunTimeSeriesData.time.asc())
        )
        records = [
            {"time": r.time.isoformat(), "parameter": r.parameter, "value": r.value, "units": r.units}
            for r in q.all()
        ]
    return {"run_id": run_id, "client_name": run.client_name, "data": records}


