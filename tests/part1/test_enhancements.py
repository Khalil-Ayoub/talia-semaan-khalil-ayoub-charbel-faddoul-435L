import pytest
from common import runtime as rt
from part1.enhancements import WriteLimiter


@pytest.mark.parametrize('service', ['assets', 'threats', 'vulnerabilities'])
def test_personal_favorites_access_duplicates_and_cascade(api, service):
    asset = api.asset()
    if service == 'assets':
        record_id = asset['id']
        assert api.request(service, 'POST', f'/{record_id}/favorite', role='analyst').status_code == 403
        with api.apps[service].app_context():
            rt.db().execute('INSERT INTO incidents(title,description,category,severity,reporter_id,asset_id,assigned_analyst_id,creation_date) VALUES(?,?,?,?,?,?,?,?)',
                ('Fixture', 'Test', 'Malware', 'High', 3, record_id, 2, rt.now()))
            rt.db().commit()
    elif service == 'threats':
        record_id = api.threat().json['data']['id']
    else:
        record_id = api.vulnerability(asset['id']).json['data']['id']
    suffix = f'/{record_id}/favorite'
    assert api.request(service, 'POST', suffix, role='employee').status_code == 403
    assert api.request(service, 'POST', '/99999/favorite', role='analyst').status_code == 404
    assert api.request(service, 'POST', suffix, role='analyst').status_code == 201
    assert api.request(service, 'POST', suffix, role='analyst').status_code == 409
    assert [r['id'] for r in api.request(service, suffix='/favorites', role='analyst').json['data']] == [record_id]
    # A second real analyst identity must not see or remove the first one's link.
    with api.apps[service].app_context():
        rt.db().execute("INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(5,'Second','second','second@example.test','fixture','Lab',?,?)", (rt.ANALYST, rt.now()))
        rt.db().commit()
    api.users['second'] = {'id': 5, 'role': rt.ANALYST}
    assert api.request(service, suffix='/favorites', role='second').json['data'] == []
    assert api.request(service, 'DELETE', suffix, role='second').status_code == 404
    if service == 'assets':
        with api.apps[service].app_context():
            rt.db().execute('DELETE FROM incidents WHERE asset_id=?', (record_id,))
            rt.db().commit()
        assert api.request(service, suffix='/favorites', role='analyst').json['data'] == []
    assert api.request(service, 'DELETE', suffix, role='analyst').status_code == 200
    assert api.request(service, 'DELETE', suffix, role='analyst').status_code == 404
    if service != 'assets':
        assert api.request(service, 'POST', suffix, role='analyst').status_code == 201
        assert api.request(service, 'DELETE', f'/{record_id}').status_code == 200
        assert api.request(service, suffix='/favorites', role='analyst').json['data'] == []


@pytest.mark.parametrize('service', ['assets', 'threats', 'vulnerabilities'])
def test_create_rate_limit_response_does_not_insert(api, monkeypatch, service):
    monkeypatch.setenv('RESOURCE_CREATE_LIMIT', '1')
    monkeypatch.setenv('RESOURCE_CREATE_WINDOW_SECONDS', '10')
    # Construct another app after configuration, sharing the isolated fixture DB.
    from part1.app import create_app
    client = create_app(service).test_client()
    path = rt.prefix('part1') + '/' + service
    # Invalid authenticated attempts count too; no records can be inserted.
    headers = {'Authorization': 'Bearer admin'}
    assert client.post(path, json={}, headers=headers).status_code == 400
    result = client.post(path, json={}, headers=headers)
    assert result.status_code == 429
    assert 1 <= int(result.headers['Retry-After']) <= 10
    assert result.json['status'] == 'error'
    assert client.get(path, headers=headers).json['data'] == []


def test_limiter_exact_expiry_isolation_and_cleanup(monkeypatch):
    monkeypatch.setenv('RESOURCE_CREATE_LIMIT', '1')
    monkeypatch.setenv('RESOURCE_CREATE_WINDOW_SECONDS', '10')
    limiter = WriteLimiter()
    current = [100.0]
    limiter.clock = lambda: current[0]
    limiter.check(1)
    limiter.check(2)
    with pytest.raises(rt.APIError) as error:
        limiter.check(1)
    assert error.value.code == 429
    current[0] = 110.0
    limiter.check(1)
    assert list(limiter.hits) == [1]


@pytest.mark.parametrize('setting,value', [('RESOURCE_CREATE_LIMIT', '0'),
    ('RESOURCE_CREATE_WINDOW_SECONDS', 'nan'), ('RESOURCE_CREATE_WINDOW_SECONDS', '-1')])
def test_limiter_invalid_config_fails_at_start(monkeypatch, setting, value):
    monkeypatch.setenv(setting, value)
    with pytest.raises(ValueError):
        WriteLimiter()


def test_relationship_query_plans_use_new_indexes(api):
    with api.apps['assets'].app_context():
        for query, index in [
            ('SELECT * FROM asset_history WHERE asset_id=? ORDER BY id', 'idx_asset_history_asset_id'),
            ('SELECT 1 FROM incidents WHERE asset_id=? AND assigned_analyst_id=2', 'idx_incidents_asset_analyst'),
            ('SELECT id FROM vulnerabilities WHERE asset_id=?', 'idx_vulnerabilities_asset_id')]:
            plan = ' '.join(row[3] for row in rt.db().execute('EXPLAIN QUERY PLAN '+query, (1,)))
            assert index in plan
