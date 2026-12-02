import json

from lunely.auth.hooks import AuthenticationHooks
from lunely.config import app_config, server_config
import socket
import threading
from lunely.config.lunely import LunelyConfig
from lunely.hooks.error import ErrorHooks
from lunely.hooks.request_hooks import RequestHooks
from lunely.hooks.sse import SSEHooks
from lunely.http.request import HTTPRequest
from lunely.http.router import HTTPRouter
from lunely.middleware.pipeline import MiddlewarePipeline
from lunely._startup.middleware import MiddlewareRegistrar
from lunely.session.session import Session
from lunely.session.session_manager import SessionManager
from lunely.session.sse_manager import SSEManager
from lunely.websocket.server import WebSocketServer
from pathlib import Path
from lunely.http.response import HTTPResponse, NotFoundResponse, SSERejectResponse
from ..lifecycle import Lifecycle
from lunely.logging import get_logger, log_error, log_info

import time

class HTTPServer:

    def __init__(
        self, 
        host: str = "0.0.0.0", 
        port: int = 8080,
        server_name: str = "Lunely Server",
        server_id: str = "lunely",
        settings: LunelyConfig | None = None
    ):
        self._lifecycle = Lifecycle()
        self._status = False
        self._router = HTTPRouter()
        self._session_manager = SessionManager()
        self._name = server_name
        self._id = server_id
        self._logger = get_logger(server_name)
        self._websocket_server = WebSocketServer(self._session_manager, server_name=server_name)
        
        self._request_hooks = RequestHooks()
        self._error_hooks = ErrorHooks()
        self._sse_hooks = SSEHooks()
        
        self._auth_hooks = AuthenticationHooks()
        
        self._middleware_pipeline = MiddlewarePipeline()

        self._settings = settings or LunelyConfig()
        
        self._address = (host, port)
        
        # SSE Manager
        self._sse_manager = SSEManager()
        
        self._startup()
        
    def get_authentication_hooks(self) -> AuthenticationHooks:
        return self._auth_hooks
        
    def _startup(self) -> None:
        # Registrar
        middleware_registrar = MiddlewareRegistrar(
            self._middleware_pipeline,
            self._session_manager,
            self._settings
        )
        middleware_registrar.register()

    def get_settings(self) -> LunelyConfig:
        return self._settings
        
    def get_name(self) -> str:
        return self._name
    
    def get_id(self) -> str:
        return self._id
        
    def get_lifecycle(self):
        return self._lifecycle

    def get_status(self):
        return self._status
    
    def get_router(self) -> HTTPRouter:
        return self._router
    
    def get_websocket_server(self) -> WebSocketServer:
        return self._websocket_server

    def get_session_manager(self) -> SessionManager:
        return self._session_manager
    
    def get_request_hooks(self) -> RequestHooks:
        return self._request_hooks
    
    def get_error_hooks(self) -> ErrorHooks:
        return self._error_hooks
    
    def get_sse_hooks(self) -> SSEHooks:
        return self._sse_hooks
    
    def get_middleware_pipeline(self) -> MiddlewarePipeline:
        return self._middleware_pipeline
    
    def get_sse_manager(self) -> SSEManager:
        return self._sse_manager

    def start(self) -> None:
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind(self._address)
        self._server.listen()
        self._status = True

        self.on_enable()

        while self.get_status():
            conn, _ = self._server.accept()
            threading.Thread(target=self.handle_client, args=(conn,)).start()

    def close(self) -> None:
        self._lifecycle.run_shutdown()
        self.on_disable()
        self._server.close()
    
    def on_enable(self) -> None:
        server_log_context = {
            "session_id": "SERVER",
            "session_ip": self._address[0],
            "method": "SYSTEM",
            "path": "/",
        }
        self._server_throw_log("Listening on " + f"{self._address}...", **server_log_context)
        self._server_throw_log(
            f"{len(self._router.get_all())} routes are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._request_hooks.get_all())} request hooks are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._middleware_pipeline.get_all())} middlewares are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._error_hooks.get_all())} error hooks are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._session_manager.get_session_hooks().get_all())} session hooks are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._websocket_server.get_access_hooks())} websocket session access hooks are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self._websocket_server.get_websocket_hooks().get_all())} websocket session hooks are registered.",
            **server_log_context,
        )
        self._server_throw_log(
            f"{len(self.get_authentication_hooks().get_all())} authentication hooks are registered.",
            **server_log_context,
        )
        
        threading.Thread(target=self.on_command).start()
        threading.Thread(target=self.time_run).start()
        
        self._lifecycle.run_startup()

    def on_disable(self) -> None:
        self.info("Server closed...")

    def handle_client(self, client_socket: socket.socket) -> None:
        data = b""
        while b"\r\n\r\n" not in data:
            raw = client_socket.recv(server_config.BUFFER_SIZE)
            if not raw:
                break
            data += raw
            
        session = None
        
        if data:
            try:
                request = HTTPRequest(data, client_socket)
                            
                # Request hooks
                for hook in self._request_hooks.get_all():
                    hook(request) 
                
                session = self._session_manager.extract_session(request)
                
                if session:
                    session.set_socket(client_socket)
                    session.touch()
                
                session_id = session.get_session_id() if session else "UNKNOWN SESSION"
                session_ip = str(client_socket.getpeername())
                if session and session.get_session_id():
                    session_label = f"{session_id[:8]}..."
                else:
                    session_label = "UNKNOWN SESSION"
                    
                method = request.get_method()
                path = request.get_url().get_full_path()
                self._server_throw_log(
                    session_id=session_label,
                    session_ip=session_ip,
                    method=method,
                    path=path,
                )
    
                headers = request.get_headers()
                upgrade = headers.get("upgrade")
                connection = headers.get("connection")
                
                if upgrade and connection:
                    self._websocket_server.handle(client_socket, request)
                    return
                
                if not self._router.is_route_by_request(request):
                    self._server_throw_log(
                        "responded with nothing, as a result server responded '404 Not Found'",
                        session_id=session_label,
                        session_ip=session_ip,
                        method=method,
                        path=path,
                    )
    
                # self.write_log(data.decode(app_config.ENCODING))
                endpoint = self.get_router().endpoint(request)
                
                middleware = self._middleware_pipeline.handle(
                    request,
                    endpoint
                )
                
                if not middleware:
                    self._logger.warning(f"Failed to receive: '{request.get_method()}', '{request.get_url().get_path()}'")
                    raise
                
                response = middleware
                
                # SERVER SENT EVENTS
                if response.is_sse():
                                        
                    if not session or not session.get_session_id():
                        log_error(session_label + " SE Connection Rejected.")
                        client_socket.sendall(SSERejectResponse().build())
                        client_socket.close()
                        return
                    
                    # if sse_session:
                    #     sse_session.get_client_socket().close()
                    #     sse_session.set_client_socket(client_socket)
                    # else:
                    #     sse_session = self._sse_manager.add(session, client_socket)
                    
                    
                    sse_session = self._sse_manager.add(session, client_socket)
                    try:
                        client_socket.sendall(response.build())
                        self.throw_log_by_session_request(
                            "SSE Connection Accepted",
                            session=session,
                            request=request
                        )
                        
                        log_info(str(len(self._sse_manager.get_all())) + " SSE Connections.")
                        for _ in self._sse_hooks.get_all():
                            _(sse_session)
                            
                        sse_session.send_sse_data(
                            json.dumps({
                                "type": "init",
                                "id": sse_session.get_id()
                            }).encode(app_config.ENCODING)
                        )
                            
                        while True:
                            client_socket.sendall(b": hearbeat\n\n")
                            time.sleep(5)
                    except:
                        self.throw_log_by_session_request(
                            f"{client_socket.getpeername()} SSE Connection Closed",
                            session=session,
                            request=request
                        )
                    finally:
                        self._sse_manager.remove(sse_session.get_id())
                        return
                        
            except Exception as exc:
                tb = exc.__traceback__
                while tb is not None:
                    self._logger.error(
                        f"{exc.__class__.__name__} "
                        f"@ {tb.tb_frame.f_code.co_filename}:{tb.tb_lineno} "
                        f"Reason: {exc}"
                    )
                    tb = tb.tb_next
                
                # Error hooks
                for hook in self._error_hooks.get_all():
                    hook(exc)
                
                response = HTTPResponse(
                    status="505",
                    reason_phrase="Internal Server Error",
                    headers={"Content-Type": "text/plain; charset=utf-8"},
                    body="Internal Server Error"
                )            
            
            # DEBUG
            # print("HTTPSERVER: ", SessionManager.size(), "sessions.")
            # print(len(RouteManager.get_all()), "ROUTES")
            # print("PATHS:", paths)
            # print("PATH:", request.get_url().get_path())
            # print("REQUEST BODY:", request.get_body())
            # print("RESPONSE BODY:", response.decode().split("\r\n\r\n",1)[1])
            # print(request.get_data(), "\r\n")
            # print(response.decode(app_config.ENCODING), "\r\n")
        else:
            response = NotFoundResponse()
            
        client_socket.sendall(response.build())
        client_socket.close()
        
    def time_run(self):
        while True:
            time.sleep(1)
            for id, session in list(self._session_manager.get_all().items()):
                if session.is_expired():
                    self._session_manager.close(id)
                    self._logger.info(
                        f"'{session.get_short_id()}' Closed due to timeout.",
                    )

    def info(self, msg: str) -> None:
        self._server_throw_log(
            msg,
            session_id="SERVER",
            session_ip=self._address[0],
            method="SYSTEM",
            path="/",
        )

    def write_log(self, log: str):
        with open(Path(__file__).parent / "log.txt", "w", encoding="utf-8") as file:
            file.write(repr(log) + "\n\n")
        with open(Path(__file__).parent / "log_.txt", "a", encoding="utf-8") as file:
            file.write(log)

    def on_command(self) -> None:
        try:
            while self.get_status():
                _ = input("> ")
        except (Exception, KeyboardInterrupt, EOFError) as e:
            self.info(str(e))
        finally:
            self.close()

    def _server_throw_log(
        self, 
        *log: str,
        session_id: str,
        session_ip: str,
        method: str,
        path: str,
    ) -> None:
        message = " ".join(log)
        self._logger.info(
            f"'{session_id}' IP: {session_ip} Method: '{method}' Path: {path} {message}"
        )
    
    def throw_log_by_session_request(
        self,
        *log: str,
        session: Session,
        request: HTTPRequest
    ):
        self._server_throw_log(
            *log,
            session_id=session.get_short_id(),
            session_ip=session.get_socket().getpeername(),
            method=request.get_method(),
            path=request.get_url().get_full_path()
        )
        
    
    # def _register_startups(self)
        
class ServerRegistrar:
    
    def __init__(self) -> None:
        pass
