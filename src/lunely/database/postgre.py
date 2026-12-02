import psycopg
from psycopg.abc import Params, QueryNoTemplate
from psycopg.rows import TupleRow


class PostgreSQL:
    
    conn: psycopg.Connection[TupleRow]
    
    def __init__(
        self,
        url: str
    ) -> None:
        self.conn = psycopg.connect(url)
        
    def connection(self) -> psycopg.Connection[TupleRow]:
        return self.conn
    
    def execute(
        self,
        query: QueryNoTemplate,
        params: Params | None = None
    ):
        with self.conn.cursor() as cur:
            cur.execute(query, params)
        self.conn.commit()