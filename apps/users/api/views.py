"""
Health check views for monitoring and load balancing.
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
from django.conf import settings
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema


@extend_schema(
    summary="Health check",
    description="Simple health check endpoint for Docker/ECS healthchecks.",
    responses={
        200: {
            'type': 'object',
            'properties': {
                'status': {'type': 'string', 'example': 'healthy'},
                'database': {'type': 'string', 'example': 'connected'},
                'cache': {'type': 'string', 'example': 'connected'}
            }
        },
    }
)
@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    Simple health check endpoint for Docker/ECS healthchecks.
    Returns 200 OK if the application is running.
    """
    health_status = {
        'status': 'healthy',
        'database': 'unknown',
        'cache': 'unknown',
    }
    
    # Check database connection
    try:
        connection.ensure_connection()
        health_status['database'] = 'connected'
    except Exception as e:
        health_status['database'] = f'error: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Check Redis connection
    try:
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            health_status['cache'] = 'connected'
    except Exception as e:
        health_status['cache'] = f'error: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    status_code = 200 if health_status['status'] == 'healthy' else 503
    return Response(health_status, status=status_code)


@extend_schema(
    summary="Get CSRF token",
    description=(
        "Sets the csrftoken cookie and returns the token in the body so a "
        "split-host SPA (app.* -> api.*) can send it as X-CSRFToken."
    ),
    responses={
        200: {
            'type': 'object',
            'properties': {'csrfToken': {'type': 'string'}},
        },
    },
    tags=['Authentication'],
)
@ensure_csrf_cookie
@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def csrf_token(request):
    """Return the current CSRF token and ensure the csrftoken cookie is set."""
    return Response({'csrfToken': get_token(request)})
