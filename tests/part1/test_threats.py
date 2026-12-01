import pytest


def test_threats_normalization_and_duplicate_constraint(api):
    first=api.threat(threat_value='EXAMPLE.TEST.')
    assert first.status_code==201
    assert first.json['data']['threat_value']=='example.test'
    assert api.threat().status_code==409
    assert len(api.request('threats').json['data'])==1


@pytest.mark.parametrize('kind,value',[('Domain','not a domain'),('IP Address','999.1.1.1'),
    ('File Hash','xyz'),('File Hash','f'*33),('Unsupported','example.test')])
def test_threats_invalid_indicators_do_not_persist(api,kind,value):
    assert api.threat(threat_type=kind,threat_value=value).status_code==400
    assert api.request('threats').json['data']==[]


def test_threats_permissions_updates_and_cleanup(api):
    tid=api.threat().json['data']['id']
    assert api.request('threats','PUT',f'/{tid}',{'severity':'Critical'},role='analyst').status_code==403
    changed=api.request('threats','PUT',f'/{tid}',{'severity':'Critical'})
    assert changed.json['data']['severity']=='Critical'
    assert api.request('threats','DELETE',f'/{tid}',role='auditor').status_code==403
    assert api.request('threats','DELETE',f'/{tid}').status_code==200
    assert api.request('threats',suffix=f'/{tid}').status_code==404


def test_threats_search_does_not_interpret_sql_or_wildcards(api):
    api.threat()
    for value in ("' OR 1=1 --",'%','_'):
        response=api.request('threats',suffix='/search',query={'source':value})
        assert response.status_code==200
        assert response.json['data']==[]
