import pytest


def test_incidents_assignment_scope_notes_and_lifecycle(api):
    iid=api.incident().json['data']['id']
    assert api.request('incidents',path=f'/incidents/{iid}',role='analyst').status_code==403
    assert api.request('incidents','PUT',f'/incidents/{iid}/assign',{'assigned_analyst_id':2}).status_code==200
    assert api.request('incidents','POST',f'/incidents/{iid}/notes',{'note_content':'Investigated'},role='analyst').status_code==201
    assert len(api.request('incidents',path=f'/incidents/{iid}',role='analyst').json['data']['notes'])==1
    assert api.request('incidents','PUT',f'/incidents/{iid}/status',{'status':'Closed'}).status_code==400
    for status in ('Under Investigation','Mitigated','Resolved','Closed'):
        response=api.request('incidents','PUT',f'/incidents/{iid}/status',{'status':status},role='analyst')
        assert response.status_code==200
    assert response.json['data']['resolution_date'] is not None
    assert api.request('incidents','PUT',f'/incidents/{iid}/status',{'status':'Open'}).status_code==400


@pytest.mark.parametrize('changes',[{'title':''},{'severity':'Unknown'},{'asset_id':True},{'asset_id':0},{'extra':1}])
def test_incidents_invalid_input(api,changes):
    assert api.incident(**changes).status_code==400


def test_incidents_employee_cannot_forge_reporter(api):
    data=dict(title='Lab',description='Fixture',category='Malware',severity='High',asset_id=1,reporter_id=1)
    assert api.request('incidents','POST',data=data,role='employee').status_code==403
    data['reporter_id']=3
    assert api.request('incidents','POST',data=data,role='employee').status_code==201
    assert len(api.request('incidents',path='/incidents/mine',role='employee').json['data'])==1
