"""Logs seguros: remove campos sensíveis e inclui request_id."""
import contextvars
import json
import logging
import re
import uuid

SENSITIVE = ("password", "token", "comment", "answer", "authorization", "cookie", "secret")
REDACTED = "[redacted]"
_PATTERN = re.compile(r"(?i)(\"?[\w-]*(?:%s)[\w-]*\"?\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|[^\s,;&}]+)" % "|".join(SENSITIVE))
request_id_var = contextvars.ContextVar("request_id", default="-")


def redact(value):
    """Remove valores de chaves sensíveis em dicts, listas e textos."""
    if isinstance(value, dict):
        return {k: REDACTED if any(s in str(k).lower() for s in SENSITIVE) else redact(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(redact(v) for v in value)
    if isinstance(value, str):
        return _PATTERN.sub(lambda m: m.group(1) + REDACTED, value)
    return value


class SensitiveDataFilter(logging.Filter):
    def filter(self, record):
        record.msg = redact(record.msg) if isinstance(record.msg, (str, dict)) else record.msg
        if isinstance(record.args, dict):
            record.args = redact(record.args)
        elif record.args:
            record.args = tuple(redact(a) if isinstance(a, (str, dict, list, tuple)) else a for a in record.args)
        for key in list(vars(record)):
            if any(s in key.lower() for s in SENSITIVE):
                setattr(record, key, REDACTED)
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {"time": self.formatTime(record), "level": record.levelname, "logger": record.name,
                   "request_id": getattr(record, "request_id", "-"), "message": redact(record.getMessage())}
        if record.exc_info:
            payload["exception"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID", "")[:64] or uuid.uuid4().hex
        request_id_var.set(request_id)
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        return response
