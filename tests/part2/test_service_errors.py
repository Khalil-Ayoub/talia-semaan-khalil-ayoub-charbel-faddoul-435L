import os
import pytest
import requests
from common import runtime as rt


@pytest.mark.parametrize('service', ['users','logs','notifications'])
def test_service_auth_roles_missing_and_safe_500(api, monkeypatch, service):
    path = '/notifications/user/3' if service == 'notifications' else '/'+service
    assert api.request(service, path=path, role=None).status_code == 401
    restricted = '/notifications' if service == 'notifications' else path
    method = 'POST' if service == 'notifications' else 'GET'
    assert api.request(service, method, restricted, data={}, role='employee').status_code == 403
    assert api.request(service, path='/not-a-route').status_code == 404
    if service == 'users':
        # Keep the identity table available; inject a failure after authentication.
        def fail(_self):
            raise RuntimeError('isolated post-authentication test failure')
        monkeypatch.setattr('part2.users.UserService.list_users', fail)
        result = api.request(service, path=path)
        assert result.status_code == 500
        assert result.json == {'status': 'error', 'message': 'Internal server error'}
        return
    table = service
    with api.apps[service].app_context():
        rt.db().execute(f'ALTER TABLE {table} RENAME TO test_hidden_{table}')
        rt.db().commit()
    try:
        result = api.request(service, path=path)
        assert result.status_code == 500
        assert 'sqlite' not in str(result.json).lower()
        assert result.json['status'] == 'error'
    finally:
        with api.apps[service].app_context():
            rt.db().execute(f'ALTER TABLE test_hidden_{table} RENAME TO {table}')
            rt.db().commit()


@pytest.mark.parametrize('service', ['users','logs','notifications'])
def test_service_liveness_readiness_failure_and_recovery(api, monkeypatch, service):
    class Reply:
        status_code = 200
        def json(self): return {'data': {'alive': True}}
    assert api.request(service, path='/health', role=None).status_code == 200
    assert api.request(service, path='/ready', role=None).status_code == 403
    key = {'X-Service-Key': os.environ['SERVICE_SECRET']}
    monkeypatch.setattr('part2.health.requests.get', lambda *a, **k: Reply())
    assert api.request(service, path='/ready', headers=key).json['data']['ready'] is True
    def unavailable(*args, **kwargs): raise requests.ConnectionError('isolated dependency failure')
    monkeypatch.setattr('part2.health.requests.get', unavailable)
    response = api.request(service, path='/ready', headers=key)
    assert response.status_code == 503 and response.json['data']['ready'] is False
    assert api.request(service, path='/health', role=None).status_code == 200
    monkeypatch.setattr('part2.health.requests.get', lambda *a, **k: Reply())
    assert api.request(service, path='/ready', headers=key).status_code == 200
