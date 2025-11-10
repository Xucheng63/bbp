from sqlalchemy.orm import Session
from . import models

def upsert_run(session: Session, run_id: str, client_name: str):
    run = session.query(models.RunClient).filter(models.RunClient.run_id == run_id).one_or_none()
    if run is None:
        run = models.RunClient(run_id=run_id, client_name=client_name)
        session.add(run)
    else:
        run.client_name = client_name
    session.flush()
    return run

def bulk_insert_timeseries(session: Session, run_id: str, tidy_rows):
    session.query(models.RunTimeSeriesData).filter(models.RunTimeSeriesData.run_id == run_id).delete()
    objs = [models.RunTimeSeriesData(run_id=run_id, time=row["time"], parameter=row["parameter"], value=row["value"], units=row.get("units")) for _, row in tidy_rows.iterrows()]
    session.bulk_save_objects(objs)
