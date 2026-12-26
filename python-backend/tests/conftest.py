import pytest


@pytest.fixture(autouse=True)
def cleanup_events():
    yield
    from test_pipeline import client
    from app.models.schema import engine, outbox

    with engine.begin() as con:
        con.execute(outbox.update().where(outbox.c.org == client.headers["x-org"]).values(sent=True))
