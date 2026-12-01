"""Isolated Part 1 API tests: real Flask/SQLite, explicit HTTP dependency doubles."""
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from common import runtime as rt
from part1.app import create_app


class Reply:
    def __init__(self, data, code=200):
        self.status_code = code
        self.data = data

    def json(self):
        return self.data


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv('PROJECT_DB', str(tmp_path / 'isolated.db'))
    monkeypatch.setenv('SERVICE_SECRET', 'isolated-pytest-secret-not-a-real-credential')
    for service in rt.SERVICE_PARTS:
        monkeypatch.delenv(service.upper() + '_BASE_URL', raising=False)
    apps = {s: create_app(s) for s in ('assets', 'threats', 'vulnerabilities')}
    clients = {s: app.test_client() for s, app in apps.items()}
    users = {name: {'id': i, 'role': role} for i, (name, role) in enumerate(
        [('admin', rt.ADMIN), ('analyst', rt.ANALYST), ('employee', rt.EMPLOYEE),
         ('auditor', rt.AUDITOR)], 1)}
    events = []
    with apps['assets'].app_context():
        for name, user in users.items():
            rt.db().execute('INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(?,?,?,?,?,?,?,?)',
                (user['id'], name, name, name+'@example.test', 'TEST FIXTURE ONLY', 'Lab', user['role'], rt.now()))
        rt.db().commit()

    def dependency(method, url, json=None, headers=None, timeout=None):
        path = urlsplit(url).path
        if path.endswith('/internal/verify'):
            user = users.get(json['token'])
            return Reply({'data': user} if user else {'message': 'Invalid token'}, 200 if user else 401)
        if path.endswith('/internal/logs'):
            events.append(json)
            return Reply({'data': {'saved': True}}, 201)
        if path.endswith('/internal/notifications'):
            return Reply({'data': {'delivered': True}}, 201)
        if '/users/id/' in path:
            user = next((u for u in users.values() if u['id']==int(path.rsplit('/',1)[1])), None)
            return Reply({'data': user} if user else {'message': 'Missing user'}, 200 if user else 404)
        if path.startswith(rt.prefix('part1')+'/assets/'):
            response = clients['assets'].open(path, method=method, headers=headers)
            return Reply(response.json, response.status_code)
        raise AssertionError('Unexpected dependency: '+url)
    monkeypatch.setattr(rt.requests, 'request', dependency)

    def request(service, method='GET', suffix='', data=None, role='admin', query=None):
        headers = {'Authorization': 'Bearer '+role} if role else {}
        return clients[service].open(rt.prefix('part1')+'/'+service+suffix,
            method=method, json=data, headers=headers, query_string=query)

    def asset(**changes):
        data = dict(asset_name='Lab asset',asset_type='Server',ip_address='192.0.2.10',
                    department='Lab',owner_id=3,criticality_level='High')
        data.update(changes)
        response=request('assets','POST',data=data)
        assert response.status_code==201,response.json
        return response.json['data']

    def threat(**changes):
        data=dict(threat_type='Domain',threat_value='example.test',description='Lab indicator',
                  severity='High',source='Local fixture')
        data.update(changes)
        return request('threats','POST',data=data)

    def vulnerability(asset_id, **changes):
        data=dict(title='Lab finding',description='Lab fixture',cve_identifier='CVE-2026-12345',
                  cvss_score=8.5,severity='High',asset_id=asset_id,discovery_source='Local fixture')
        data.update(changes)
        return request('vulnerabilities','POST',data=data)
    yield SimpleNamespace(request=request,apps=apps,clients=clients,users=users,events=events,
                          asset=asset,threat=threat,vulnerability=vulnerability)
