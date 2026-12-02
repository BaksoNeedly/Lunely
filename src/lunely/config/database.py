from dataclasses import dataclass

from lunely.database.postgre import PostgreSQL

@dataclass
class DatabaseConfig:
    enabled: bool = False
    backend: PostgreSQL|None = None