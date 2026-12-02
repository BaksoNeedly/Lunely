from typing import Callable

from lunely.session.sse import SSESession

Handler = Callable[[SSESession], None]

class SSEHooks:
    
    def __init__(self) -> None:
        self._sessions: list[Handler] = []
    
    def get_all(self) -> list[Handler]:
        return self._sessions
    
    def add(self, handler: Handler) -> Handler:
        self._sessions.append(handler)
        return handler