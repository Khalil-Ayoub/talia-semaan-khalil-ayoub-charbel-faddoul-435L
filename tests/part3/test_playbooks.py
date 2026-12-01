import pytest


def test_playbooks_ordered_actions_history_and_cascade(api):
    pid=api.playbook().json['data']['id']
    action=api.request('playbooks','POST',f'/playbooks/{pid}/actions',{'description':'Contain','step_number':1,'assigned_user_id':2})
    assert action.status_code==201
    aid=action.json['data']['id']
    assert api.request('playbooks','PUT',f'/actions/{aid}/status',{'status':'Completed'}).status_code==400
    for status in ('In Progress','Completed'):
        assert api.request('playbooks','PUT',f'/actions/{aid}/status',{'status':status}).status_code==200
    detail=api.request('playbooks',path=f'/playbooks/{pid}').json['data']
    assert [h['status'] for h in detail['actions'][0]['history']]==['Pending','In Progress','Completed']
    assert api.request('playbooks','PUT',f'/actions/{aid}/status',{'status':'Pending'}).status_code==409
    assert api.request('playbooks','DELETE',f'/playbooks/{pid}').status_code==200
    assert api.request('playbooks',path=f'/playbooks/{pid}').status_code==404


@pytest.mark.parametrize('step',[0,-1,True,2**63])
def test_playbooks_invalid_step_boundaries(api,step):
    pid=api.playbook().json['data']['id']
    assert api.request('playbooks','POST',f'/playbooks/{pid}/actions',{'description':'Lab','step_number':step}).status_code==400


def test_playbooks_recommendation_matching_scope_and_empty(api):
    iid=api.incident().json['data']['id']
    match=api.playbook().json['data']['id']
    api.playbook(name='Different category',incident_category='Phishing')
    result=api.request('playbooks',path=f'/playbooks/recommendations/{iid}')
    assert result.status_code==200
    assert [r['id'] for r in result.json['data']['recommendations']]==[match]
    assert result.json['data']['recommendations'][0]['score']==2
    assert api.request('playbooks',path=f'/playbooks/recommendations/{iid}',role='analyst').status_code==403
    assert api.request('playbooks',path=f'/playbooks/recommendations/{iid}',role='employee').status_code==403
    assert api.request('playbooks',path='/playbooks/recommendations/999').status_code==404
    other=api.incident(category='No matching response').json['data']['id']
    assert api.request('playbooks',path=f'/playbooks/recommendations/{other}').json['data']['recommendations']==[]


def test_playbooks_history_batching_keeps_order_with_constant_query_count(api):
    from common import runtime as rt
    statements=[]
    @api.apps['playbooks'].before_request
    def trace_reads():
        rt.db().set_trace_callback(statements.append)
    pid=api.playbook().json['data']['id']
    with api.apps['playbooks'].app_context():
        for step in (2,1,3):
            cursor=rt.db().execute('INSERT INTO response_actions(playbook_id,description,step_number,status) VALUES(?,?,?,?)',
                                  (pid,'Fixture',step,'Pending'))
            for status in ('Pending','In Progress'):
                rt.db().execute('INSERT INTO action_history(action_id,status,changed_by,timestamp) VALUES(?,?,?,?)',
                                (cursor.lastrowid,status,1,rt.now()))
        rt.db().commit()
    statements.clear()
    result=api.request('playbooks',path=f'/playbooks/{pid}').json['data']
    assert [a['step_number'] for a in result['actions']]==[1,2,3]
    assert all([h['status'] for h in a['history']]==['Pending','In Progress'] for a in result['actions'])
    assert len([s for s in statements if s.lstrip().upper().startswith('SELECT')])==3
