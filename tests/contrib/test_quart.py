import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest
from quart import Quart

from tests.testmodels import Tournament
from tortoise.context import get_current_context
from tortoise.contrib.quart import register_tortoise
from tortoise.log import logger


@pytest.mark.asyncio
async def test_register_tortoise_queries_from_requests() -> None:
    # Quart runs before_serving in the lifespan task and requests in other tasks.
    app = Quart(__name__)

    @app.route("/")
    async def index() -> str:
        tournament = await Tournament.create(name="quart")
        return str(await Tournament.filter(pk=tournament.pk).count())

    register_tortoise(
        app,
        db_url="sqlite://:memory:",
        modules={"models": ["tests.testmodels"]},
        generate_schemas=True,
    )

    async with app.test_app() as test_app:
        response = await test_app.test_client().get("/")
        assert response.status_code == 200
        assert await response.get_data(as_text=True) == "1"

    # after_serving releases the context again.
    assert get_current_context() is None


def test_generate_schemas_command(tmp_path) -> None:
    db_path = tmp_path / "db.sqlite3"
    app = Quart(__name__)
    register_tortoise(app, db_url=f"sqlite://{db_path}", modules={"models": ["tests.testmodels"]})

    # A new thread has no event loop, like the main thread of the quart command on Python 3.14+.
    log_level = logger.level
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(app.test_cli_runner().invoke, args=["generate-schemas"]).result()
    finally:
        logger.setLevel(log_level)

    assert result.exit_code == 0, repr(result.exception)
    with closing(sqlite3.connect(db_path)) as conn:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert "tournament" in tables
