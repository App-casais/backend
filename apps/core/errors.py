from django.http import JsonResponse
from rest_framework.exceptions import APIException
from rest_framework.response import Response


class AppError(APIException):
    status_code = 400
    default_code = "validation_error"
    default_detail = "Request could not be processed."

    def __init__(self, code=None, message=None, status_code=None, details=None):
        self.status_code = status_code or self.status_code
        self.app_code = code or self.default_code
        self.message = message or self.default_detail
        self.details = details
        super().__init__(self.message, self.app_code)


def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)
    if isinstance(exc, AppError):
        return Response({"error": {"code": exc.app_code, "message": exc.message, "details": exc.details}}, status=exc.status_code)
    if response is None:
        return Response({"error": {"code": "internal_error", "message": "Unexpected server error.", "details": None}}, status=500)
    codes = {400: "validation_error", 401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict", 429: "rate_limited"}
    message = "Request could not be processed."
    return Response({"error": {"code": codes.get(response.status_code, "validation_error"), "message": message, "details": response.data if response.status_code == 400 else None}}, status=response.status_code)


def not_found_handler(request, exception=None):
    return JsonResponse({"error": {"code": "not_found", "message": "Resource not found.", "details": None}}, status=404)


def server_error_handler(request):
    return JsonResponse({"error": {"code": "internal_error", "message": "Unexpected server error.", "details": None}}, status=500)
