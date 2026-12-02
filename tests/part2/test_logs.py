import pytest
from part2.core import database


def payload(**changes):
    data = dict(user_id=1, action='Lab', description='Fixture', severity='Information', related_service='users')
    data.update(changes)
    return data


def test_logs_create_search_immutable_and_delete(api):
    result = api.request('logs', 'POST', data=payload())
    assert result.status_code == 201
    lid = result.json['data']['id']
    assert api.request('logs', path='/logs/search', query={'action':'Lab'}).json['data'][0]['id'] == lid
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        with database() as connection:
            connection.execute('UPDATE logs SET action=? WHERE id=?', ('tampered',lid))
    assert api.request('logs', 'DELETE', f'/logs/{lid}', role='auditor').status_code == 403
    assert api.request('logs', 'DELETE', f'/logs/{lid}').status_code == 200
    assert api.request('logs', path=f'/logs/{lid}').status_code == 404


@pytest.mark.parametrize('field,value', [('user_id', True), ('user_id', 0), ('severity', 'Unknown'),
    ('action', ''), ('description', 'x'*2001)])
def test_logs_invalid_input(api, field, value):
    assert api.request('logs', 'POST', data=payload(**{field:value})).status_code == 400


@pytest.mark.parametrize('query', [{'date':'bad'}, {'user_id':'0'}, {'user_id':'NaN'}, {'unknown':'x'}])
def test_logs_invalid_filters(api, query):
    assert api.request('logs', path='/logs/search', query=query).status_code == 400
