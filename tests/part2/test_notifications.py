import pytest


def test_notifications_v1_v2_coexist_and_stable_paging(api):
    ids = [api.notification().json['data']['id'] for _ in range(3)]
    v1 = api.request('notifications', path='/notifications/user/3', role='employee')
    assert isinstance(v1.json['data'], list) and len(v1.json['data']) == 3
    first = api.request('notifications', path='/v2/notifications/user/3', role='employee', query={'page_size':2}).json['data']
    second = api.request('notifications', path='/v2/notifications/user/3', role='employee', query={'page_size':2,'page':2}).json['data']
    assert [r['id'] for r in first['items']+second['items']] == ids[::-1]
    assert first['total'] == 3 and first['has_next'] and not second['has_next']
    assert first['api_version'] == 2 and first['items'][0]['is_read'] is False
    assert 'is_read' not in v1.json['data'][0]
    assert api.request('notifications', path='/v2/notifications/user/3', role='analyst').status_code == 403


@pytest.mark.parametrize('query', [{'page':0}, {'page_size':101}, {'page':'bad'}, {'unknown':1}])
def test_notifications_v2_invalid_paging(api, query):
    assert api.request('notifications', path='/v2/notifications/user/3', query=query).status_code == 400


def test_notifications_mark_read_idempotent_owner_and_delete(api):
    nid = api.notification().json['data']['id']
    assert api.request('notifications', 'PUT', f'/notifications/{nid}/read', role='analyst').status_code == 403
    one = api.request('notifications', 'PUT', f'/notifications/{nid}/read', role='employee')
    two = api.request('notifications', 'PUT', f'/notifications/{nid}/read', role='employee')
    assert one.json['data']['read_date'] == two.json['data']['read_date']
    assert api.request('notifications', 'DELETE', f'/notifications/{nid}').status_code == 200
    assert api.request('notifications', path=f'/notifications/{nid}').status_code == 404


@pytest.mark.parametrize('changes', [{'user_id':0}, {'title':''}, {'severity':'Unknown'}, {'message':'x'*4001}])
def test_notifications_invalid_creation(api, changes):
    assert api.notification(**changes).status_code == 400
