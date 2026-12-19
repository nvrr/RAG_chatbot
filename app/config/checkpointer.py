
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver

from app.config.settings import get_settings


settings = get_settings()

checkpointer_pool = ConnectionPool(
    conninfo=settings.DATABASE_URL.get_secret_value(),
    min_size=1,
    max_size=5,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
    },
    open=False,
)

checkpointer = PostgresSaver(checkpointer_pool)
