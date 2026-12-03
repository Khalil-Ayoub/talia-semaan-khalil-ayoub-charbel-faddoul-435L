"""Talia Semaan: inexpensive liveness and dependency-aware readiness checks."""
import requests

from part2.core import ApiProblem, database, internal_request_allowed, service_url


def register_health_routes(blueprint, service):
    @blueprint.get('/health')
    def health():
        # Liveness reports this process only; readiness checks dependencies below.
        return {'status': 'success', 'data': {'service': service, 'alive': True}}

    @blueprint.get('/ready')
    def ready():
        if not internal_request_allowed():
            raise ApiProblem(403, 'Invalid service key')
        checks = {}
        try:
            with database() as connection:
                connection.execute('SELECT 1 FROM users LIMIT 1').fetchone()
            checks['database'] = True
        except Exception:
            checks['database'] = False
        # Check liveness, never /ready: logs and users have mutual runtime needs.
        dependencies = {'users': ('logs',), 'logs': ('users',),
                        'notifications': ('users', 'logs')}[service]
        for dependency in dependencies:
            try:
                response = requests.get(service_url(dependency, 'health'), timeout=2)
                checks[dependency] = (response.status_code == 200
                                      and response.json().get('data', {}).get('alive') is True)
            except (requests.RequestException, ValueError, AttributeError):
                checks[dependency] = False
        healthy = all(checks.values())
        return {'status': 'success' if healthy else 'error', 'data': {
            'service': service, 'ready': healthy, 'checks': checks}}, 200 if healthy else 503
