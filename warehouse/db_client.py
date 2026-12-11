"""DuckDB Analytical Warehouse client connection manager."""
import threading
import duckdb
from pathlib import Path
from typing import Optional
from config.settings import settings
from warehouse.schema import SCHEMA_STATEMENTS

class WarehouseClient:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = str(db_path or settings.DB_PATH)
        self._lock = threading.RLock()
        self._init_db()

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Returns a connected DuckDB instance."""
        return duckdb.connect(self.db_path)

    def _init_db(self) -> None:
        """Initializes tables if they do not exist."""
        with self._lock, self.get_connection() as conn:
            for statement in SCHEMA_STATEMENTS:
                conn.execute(statement)

    def execute(self, query: str, params: Optional[tuple] = None):
        """Executes a non-fetching statement."""
        with self._lock, self.get_connection() as conn:
            if params:
                return conn.execute(query, params)
            return conn.execute(query)

    def query_df(self, query: str, params: Optional[tuple] = None):
        """Runs query and returns a pandas/duckdb relation."""
        with self._lock, self.get_connection() as conn:
            if params:
                return conn.execute(query, params).df()
            return conn.execute(query).df()

# Global warehouse instance
warehouse = WarehouseClient()

