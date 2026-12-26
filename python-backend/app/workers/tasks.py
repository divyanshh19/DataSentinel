import os
import time
import asyncio
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from celery import Celery
from sqlalchemy.exc import OperationalError
from app.core.config import now, log
from app.models.schema import *
from app.pipelines.runner import execute, finish

celery = Celery("sentinel", broker=os.getenv("REDIS_URL"))
celery.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_transport_options={"max_retries": 1},
    task_publish_retry=False,
)
pool = ThreadPoolExecutor(3)


@celery.task
def work(key):
    for attempt in range(3):
        try:
            with engine.begin() as con:
                job = (
                    con.execute(select(runs).where(runs.c.id == key).with_for_update())
                    .mappings()
                    .first()
                )
                if not job or job["status"] != "QUEUED":
                    return
                job = dict(job)
                job.update(
                    lease=uid(),
                    status="RUNNING",
                    error=None,
                    ended_at=None,
                    started_at=now(),
                    attempts=job["attempts"] + 1,
                )
                con.execute(runs.update().where(runs.c.id == key).values(**{**job, "updated_at": now()}))
            log("started", job=key, correlation=job["correlation"])
            if job["kind"] == "INVESTIGATE":
                from ai.graphs.investigate import investigate

                result = asyncio.run(investigate(job))
                with engine.begin() as con:
                    finish(con, job, result)
            else:
                execute(job)
            log("finished", job=key, correlation=job["correlation"])
            return
        except Exception as exc:
            retry = isinstance(exc, (OperationalError, TimeoutError)) and attempt < 2
            error = type(exc).__name__
            import traceback

            log(
                "processing_error",
                job=key,
                error=error,
                location=[(s.name, s.lineno) for s in traceback.extract_tb(exc.__traceback__)[-5:]],
            )
            if "job" not in locals() or not job:
                raise
            with engine.begin() as con:
                changed = con.execute(
                    runs.update()
                    .where(runs.c.id == key, runs.c.lease == job["lease"])
                    .values(
                        status="QUEUED" if retry else "FAILED",
                        active_key=job["active_key"] if retry else None,
                        lease=None,
                        ended_at=now(),
                        error=error,
                    )
                ).rowcount
                if not changed:
                    return
                step(con, job, "Retry" if retry else "Failure", error)
                if not retry:
                    emit(
                        con,
                        job,
                        kind="DEPENDENCY" if isinstance(exc, OperationalError) else "PIPELINE",
                        severity="CRITICAL",
                        title=job["name"] + " failed (" + error + ")",
                    )
                    return
            time.sleep(2**attempt)


def dispatch(key):
    if os.getenv("EXECUTOR") == "celery":
        work.delay(key)
    else:
        pool.submit(work.run, key)


def recover():
    with engine.begin() as con:
        stale = runs.c.updated_at < now() - timedelta(minutes=10)
        con.execute(
            runs.update().where(runs.c.status == "RUNNING", stale).values(status="QUEUED", lease=None)
        )
        keys = list(con.scalars(select(runs.c.id).where(runs.c.status == "QUEUED").limit(100)))
    for key in keys:
        dispatch(key)
