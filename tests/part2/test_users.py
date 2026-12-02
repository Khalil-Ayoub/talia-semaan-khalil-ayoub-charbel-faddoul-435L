import pytest
from part2 import core


def registration(**changes):
    data = dict(full_name='New employee', username='new', email='new@example.test',
                password='long-fixture-password', department='Lab', role='Regular Employee/User')
    data.update(changes)
    return data


def test_users_create_login_profile_and_safe_fields(api):
    result = api.request('users', 'POST', '/users/register', registration(), role=None)
    assert result.status_code == 201
    uid = result.json['data']['id']
    assert 'password_hash' not in result.json['data']
    login = api.request('users', 'POST', '/users/login', {'username': 'new', 'password': 'long-fixture-password'}, role=None)
    assert login.status_code == 200
    result = api.request('users', 'PUT', f'/users/{uid}', {'department': 'Engineering'})
    assert result.status_code == 200 and result.json['data']['department'] == 'Engineering'


@pytest.mark.parametrize('field,value', [('email', 'bad'), ('password', 'short'),
    ('username', ''), ('role', 'Unknown'), ('full_name', 'x'*121)])
def test_users_invalid_registration(api, field, value):
    assert api.request('users', 'POST', '/users/register', registration(**{field:value})).status_code == 400


def test_users_duplicate_privilege_and_logical_delete(api):
    assert api.request('users', 'POST', '/users/register', registration(username='admin')).status_code == 409
    assert api.request('users', 'POST', '/users/register', registration(role='Auditor'), role=None).status_code == 403
    assert api.request('users', 'DELETE', '/users/3').status_code == 200
    assert api.request('users', path='/users/id/3').status_code == 404


def test_users_signing_rotation_grace_retirement_and_live_account(api, monkeypatch):
    with core.database() as connection:
        original = core.issue_token(1)
        monkeypatch.setenv('TOKEN_SIGNING_KEY', 'A'*64)
        with pytest.raises(core.ApiProblem):
            core.token_user(connection, original)
        old = core.issue_token(1)
        monkeypatch.setenv('TOKEN_SIGNING_KEY', 'B'*64)
        monkeypatch.setenv('PREVIOUS_TOKEN_SIGNING_KEY', 'A'*64)
        new = core.issue_token(1)
        assert core.token_user(connection, old)['id'] == 1
        assert core.token_user(connection, new)['id'] == 1
        monkeypatch.delenv('PREVIOUS_TOKEN_SIGNING_KEY')
        with pytest.raises(core.ApiProblem):
            core.token_user(connection, old)
        assert core.token_user(connection, new)['id'] == 1
        connection.execute("UPDATE users SET account_status='Suspended' WHERE id=1")
        with pytest.raises(core.ApiProblem):
            core.token_user(connection, new)


def test_users_bad_signing_config_fails_safely(api, monkeypatch):
    monkeypatch.setenv('TOKEN_SIGNING_KEY', 'short')
    with pytest.raises(core.ApiProblem) as error:
        core.issue_token(1)
    assert error.value.status_code == 503
