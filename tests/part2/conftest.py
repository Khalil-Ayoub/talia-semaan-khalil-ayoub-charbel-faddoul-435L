"""Talia's Sprint II tests: real database and HTTP-boundary doubles."""
from types import SimpleNamespace
import pytest
from werkzeug.security import generate_password_hash
from common import runtime as rt
from part2 import core
from part2.app import create_app


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv('PROJECT_DB', str(tmp_path/'talia.db'))
    monkeypatch.setenv('SERVICE_SECRET', 'isolated-test-internal-key-at-least-32-characters')
    monkeypatch.delenv('TOKEN_SIGNING_KEY', raising=False)
    monkeypatch.delenv('PREVIOUS_TOKEN_SIGNING_KEY', raising=False)
    apps = {s: create_app(s) for s in ('users', 'logs', 'notifications')}
    users = {}
    with apps['users'].app_context():
        for i, (name, role) in enumerate([('admin', rt.ADMIN), ('analyst', rt.ANALYST),
                                        ('employee', rt.EMPLOYEE), ('auditor', rt.AUDITOR)], 1):
            rt.db().execute('INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(?,?,?,?,?,?,?,?)',
                (i, name, name, name+'@example.test', generate_password_hash('fixture-password-long'), 'Lab', role, rt.now()))
            users[name] = {'id': i, 'role': role, 'account_status': 'Active'}
        rt.db().commit()
    tokens = {name: core.issue_token(user['id']) for name, user in users.items()}
    identities = {tokens[name]: user for name, user in users.items()}

    def verify(token):
        if token not in identities:
            raise core.ApiProblem(401, 'Invalid token')
        return identities[token]
    monkeypatch.setattr(core, 'verify_remote_token', verify)
    monkeypatch.setattr(core, 'audit', lambda *args, **kwargs: None)
    monkeypatch.setattr('part2.users.audit', lambda *args, **kwargs: None)
    clients = {s: app.test_client() for s, app in apps.items()}

    def request(service, method='GET', path=None, data=None, role='admin', query=None, headers=None):
        auth = {'Authorization': 'Bearer '+tokens[role]} if role else {}
        auth.update(headers or {})
        return clients[service].open('/talia-semaan'+(path or '/'+service), method=method,
            json=data, headers=auth, query_string=query)

    def notification(user_id=3, **changes):
        data = dict(user_id=user_id, title='Lab', message='Fixture',
                    notification_type='Security Alert', severity='High')
        data.update(changes)
        return request('notifications', 'POST', data=data)
    yield SimpleNamespace(apps=apps, request=request, users=users, tokens=tokens, notification=notification)
