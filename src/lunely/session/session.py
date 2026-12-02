import socket
import time

class Session:
    
    last_seen: float

    def __init__(
        self, 
        id: str, 
        client_socket: socket.socket, 
        username: str|None = None,
        email: str|None = None
    ):
        self._session_id = id
        self._username: str|None = username
        self._email = email
        self._is_authenticated = False
        self._client_socket = client_socket
        
        self.last_seen = time.monotonic()
        
    def touch(self) -> None:
        self.last_seen = time.monotonic()
        
    def is_expired(self) -> bool:
        return time.monotonic() - self.last_seen >= 1800
        
    def get_session_id(self) -> str:
        return self._session_id
    
    def get_short_id(self) -> str:
        return f"{self._session_id[:8]}..."

    def get_username(self) -> str | None:
        return self._username

    def get_email(self) -> str | None:
        return self._email

    def set_username(self, username: str|None) -> None:
        self._username = username

    def set_email(self, email: str) -> None:
        self._email = email

    def get_socket(self) -> socket.socket:
        return self._client_socket

    def set_socket(self, client_socket: socket.socket) -> None:
        self._client_socket = client_socket

    def is_authenticated(self) -> bool:
        return self._is_authenticated

    def authenticate(self) -> None:
        self._is_authenticated = True

    def reset(self) -> None:
        self._is_authenticated = False
        self._username = None
        self._email = None  