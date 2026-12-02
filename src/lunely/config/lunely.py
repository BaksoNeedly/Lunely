from lunely.config.database import DatabaseConfig
from lunely.config.repository import RepositoryConfig
from lunely.repositories.user import UserRepository

class LunelyConfig:
    def __init__(
        self,
        *,
        database: DatabaseConfig | None = None,
        repository: RepositoryConfig | None = None,
        session_timeout: float = 1800
    ) -> None:
        self.database = database or DatabaseConfig()
        self.repository = repository or RepositoryConfig()
        self.session_timeout = session_timeout

        backend = self.database.backend        
        if self.is_user_repository_enabled() and backend:
            print("lewat")
            UserRepository(backend).create_table()
            
    def get_database(self) -> DatabaseConfig:
        return self.database
        
    def is_database_enabled(self) -> bool:
        return self.database.enabled
    

    def is_user_repository_enabled(self) -> bool:
        return self.repository.user_repository
