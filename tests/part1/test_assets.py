import pytest
from common import runtime as rt


def test_assets_crud_history_and_literal_search(api):
    asset=api.asset(asset_name='Literal % asset')
    aid=asset['id']
    result=api.request('assets','PUT',f'/{aid}',{'status':'Under Maintenance'})
    assert result.status_code==200
    history=api.request('assets',suffix=f'/{aid}/history').json['data']
    assert [h['snapshot']['status'] for h in history]==['Active','Under Maintenance']
    assert len(api.request('assets',suffix='/search',query={'asset_name':'%'}).json['data'])==1
    api.asset(asset_name='Unrelated record')
    assert len(api.request('assets',suffix='/search',query={'asset_name':'%'}).json['data'])==1
    assert api.request('assets','DELETE',f'/{aid}').status_code==200
    assert api.request('assets',suffix=f'/{aid}').status_code==404


@pytest.mark.parametrize('field,value',[('ip_address','invalid'),('owner_id',True),
    ('owner_id',0),('owner_id',2**63),('asset_type','Unknown'),('criticality_level','Extreme')])
def test_assets_invalid_input_does_not_write(api,field,value):
    data=dict(asset_name='Lab',asset_type='Server',ip_address='192.0.2.10',
              department='Lab',owner_id=3,criticality_level='High')
    data[field]=value
    assert api.request('assets','POST',data=data).status_code==400
    assert api.request('assets').json['data']==[]


def test_assets_analyst_only_sees_assigned_incident_assets(api):
    related=api.asset();api.asset(asset_name='Not assigned')
    with api.apps['assets'].app_context():
        rt.db().execute('INSERT INTO incidents(title,description,category,severity,reporter_id,asset_id,assigned_analyst_id,creation_date) VALUES(?,?,?,?,?,?,?,?)',
            ('Lab incident','Test','Malware','High',3,related['id'],2,rt.now()))
        rt.db().commit()
    records=api.request('assets',suffix='/search',role='analyst').json['data']
    assert [r['id'] for r in records]==[related['id']]
    assert api.request('assets',role='analyst').status_code==403


def test_assets_foreign_key_prevents_orphan_vulnerability(api):
    aid=api.asset()['id']
    assert api.vulnerability(aid).status_code==201
    assert api.request('assets','DELETE',f'/{aid}').status_code==409
    assert api.request('assets',suffix=f'/{aid}').status_code==200
