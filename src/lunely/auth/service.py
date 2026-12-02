from lunely.auth.hooks import AuthenticationHooks
from lunely.session.session import Session


class AuthenticationService:
    
    def __init__(self, hooks: AuthenticationHooks) -> None:
        self._hooks = hooks
        
    def authenticate(self, session: Session|None) -> bool:
        if not session:
            return False
        return self._hooks.check(session)