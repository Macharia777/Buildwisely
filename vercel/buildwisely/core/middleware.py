
"""Custom middleware utilities."""
import logging

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Log basic request metadata for audit trails."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        logger.info(
            'request',
            extra={'path': request.path, 'method': request.method, 'status': response.status_code},
        )
        return response
