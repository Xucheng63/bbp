from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class UploadResponse(BaseModel):
    run_id: str
    client_name: str
    parameters: List[str]

class TimeSeriesPoint(BaseModel):
    time: datetime
    parameter: str
    value: float
    units: Optional[str] = None

class RunDataResponse(BaseModel):
    run_id: str
    client_name: str
    data: List[TimeSeriesPoint]
