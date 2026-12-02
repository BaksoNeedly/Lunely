import socket
from uuid import uuid4

from lunely.session.session import Session
from lunely.session.sse import SSESession


class SSEManager:
    
    def __init__(
        self,
    ) -> None:
        self._clients: dict[str, SSESession] = {}
        
    def get_all(self) -> dict[str, SSESession]:
        return self._clients
    
    def get(self, id: str) -> SSESession | None:
        return self._clients.get(id)
        
    def add(self, session: Session, client_socket: socket.socket) -> SSESession:
        id = uuid4().hex
        sse_session = SSESession(id, session, client_socket)        
        self._clients[id] = sse_session
        return sse_session
        
    def remove(self, id: str) -> None:
        target = self._clients.get(id)
        if target: target.close()
        self._clients.pop(id)