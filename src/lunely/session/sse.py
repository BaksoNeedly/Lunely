import socket

from lunely.session.session import Session


class SSESession:
    
    def __init__(
        self,
        id: str,
        session: Session,
        client_socket: socket.socket
    ) -> None:
        self._id = id
        self._session = session
        self._client_socket = client_socket
        
    def to_data(self) -> dict[str, str]:
        return {
            "id": self._id,
            "session_id": self._session.get_session_id(),
            "client_ip": self._client_socket.getpeername()[0],
            "client_ip": self._client_socket.getpeername()[1],
        }
        
    def get_id(self) -> str:
        return self._id
        
    def get_ip(self) -> str:
        return self._client_socket.getpeername()[0]
    
    def get_port(self) -> str:
        return self._client_socket.getpeername()[1]
    
    def get_session(self) -> Session:
        return self._session
        
    def get_client_socket(self) -> socket.socket:
        return self._client_socket
    
    def set_client_socket(self, client_socket: socket.socket) -> None:
        self._client_socket = client_socket
        
    def send_sse_data(self, data: bytes) -> None:
        if not self._client_socket:
            return
        self._client_socket.sendall(b"data: " + data + b"\n\n")
        
    # WARNING, Close it directly, will cause a bug.
    # Better to close it by SSEManager remove().
    def close(self) -> bool:
        self._client_socket.close()
        return True
        