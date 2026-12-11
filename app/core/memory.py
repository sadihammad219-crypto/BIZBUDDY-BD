from functools import lru_cache
import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver

from app.services.database import DEFAULT_DATABASE_PATH


CHECKPOINT_DATABASE_PATH = (
    DEFAULT_DATABASE_PATH.parent / "agent_memory.sqlite3"
)


@lru_cache(maxsize=1)
def get_checkpointer() -> SqliteSaver:
    """Return a persistent SQLite checkpointer for conversations."""

    CHECKPOINT_DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        CHECKPOINT_DATABASE_PATH,
        timeout=5,
        check_same_thread=False,
    )

    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA journal_mode = WAL")

    checkpointer = SqliteSaver(connection)
    checkpointer.setup()

    return checkpointer
