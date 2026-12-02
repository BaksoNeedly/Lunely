from collections.abc import Callable

from .request import HTTPRequest
from .response import HTTPResponse, NotFoundResponse

Handler = Callable[[HTTPRequest], HTTPResponse]
Endpoint = Callable[[HTTPRequest], HTTPResponse]

class HTTPRouter:

    def __init__(self):
        self._routes: dict[tuple[str, str], Handler] = {}
        self._dynamic_handlers = {}

    def get_all(self) -> dict[tuple[str,str], Handler]:
        return self._routes
    
    def is_route(self, route: tuple[str, str]) -> bool:
        return self._routes.get(route) is not None
    
    def is_route_by_request(self, request: HTTPRequest) -> bool:
        return self.is_route((request.get_method(), request.get_url().get_path()))

    def get(self, path: str, handler: Handler):
        self.register("GET", path, handler)

    def post(self, path: str, handler: Handler):
        self.register("POST", path, handler)
        
    def delete(self, path: str, handler: Handler):
        self.register("DELETE", path, handler)

    def route(self, request: HTTPRequest) -> HTTPResponse | None:
        method = request.get_method()
        path = request.get_url().get_path()

        handler = self.resolve(method, path)
        if not handler:
            return None

        return handler(request)
    
    def endpoint(self, request: HTTPRequest) -> Endpoint:
        method = request.get_method()
        path = request.get_url().get_path()

        handler = self.resolve(method, path)
        
        def not_found_endpoint(_request: HTTPRequest) -> HTTPResponse:
            return NotFoundResponse()
        if not handler:
            return not_found_endpoint

        return handler
    
    def register(self, method: str, path: str, handler: Handler) -> None:
        self._routes[(method.upper(), path)] = handler

    def resolve(self, method: str, path: str) -> Handler | None:
        handler = self._routes.get((method.upper(), path))
        if handler:
            return handler