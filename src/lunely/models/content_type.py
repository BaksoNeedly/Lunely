from enum import Enum


class ContentType(Enum):
    
    TEXT_PLAIN = "text/plain"
    TEXT_HTML = "text/html"
    APPLICATION_JSON = "application/json"
    TEXT_JAVASCRIPT = "text/javascript"
    TEXT_EVENT_STREAM = "text/event-stream"