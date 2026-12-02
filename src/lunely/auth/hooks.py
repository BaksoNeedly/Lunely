from typing import Callable

from lunely.session.session import Session

Handler = Callable[[Session|None], bool]

class AuthenticationHooks:
    
    def __init__(self) -> None:
        self._hooks: list[Handler] = []
        
    def get_all(self) -> list[Handler]:
        return self._hooks
    
    def add(self, check: Handler):
        self._hooks.append(check)
        
    def check(self, session: Session) -> bool:
        return all(hook(session) for hook in self._hooks)