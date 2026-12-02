from psycopg import sql

from lunely.database.postgre import PostgreSQL


class UserRepository:
    
    table: str = "lunely_users"
    
    def __init__(
        self,
        postgre: PostgreSQL
    ) -> None:
        self.postgre = postgre
        self.conn = postgre.conn
        
    def create_table(self, query: sql.SQL | None = None) -> None:
        q = query or sql.SQL(
            """
            CREATE TABLE IF NOT EXISTS {table}
            (
                uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                id SERIAL UNIQUE NOT NULL,
                username VARCHAR(15) NOT NULL,
                email VARCHAR(255) NOT NULL,
                hash_password TEXT NOT NULL
            )
            """
        ).format(
            table=sql.Identifier(self.table)
        )
        
        with self.conn.cursor() as cur:
            cur.execute(query=q)
        self.conn.commit()