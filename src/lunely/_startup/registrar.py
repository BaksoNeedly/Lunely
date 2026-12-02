from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lunely.http.server import HTTPServer


class Registrar(ABC):
    def __init__(self, http_server: HTTPServer) -> None:
        self._http_server = http_server

    def get_http_server(self) -> HTTPServer:
        return self._http_server

    @abstractmethod
    def register(self) -> None:
        ...
