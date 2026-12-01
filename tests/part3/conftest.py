"""Charbel's Sprint II API fixture: real SQLite, explicit dependency doubles."""
from types import SimpleNamespace
from urllib.parse import urlsplit
import pytest
from common import runtime as rt
from part3.app import create_app


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv('PROJECT_DB', str(tmp_path/'charbel.db'))
    monkeypatch.setenv('SERVICE_SECRET', 'isolated-charbel-key-at-least-32-characters')
    apps = {s:create_app(s) for s in ('incidents','reports','playbooks')}
    users = {name:{'id':i, 'role':role, 'account_status':'Active'} for i,(name,role) in enumerate(
        [('admin',rt.ADMIN),('analyst',rt.ANALYST),('employee',rt.EMPLOYEE),('auditor',rt.AUDITOR)],1)}
    with apps['incidents'].app_context():
        for name,user in users.items():
            rt.db().execute('INSERT INTO users(id,full_name,username,email,password_hash,department,role,created_date) VALUES(?,?,?,?,?,?,?,?)',
                (user['id'],name,name,name+'@example.test','fixture','Lab',user['role'],rt.now()))
        rt.db().execute("INSERT INTO assets(id,asset_name,asset_type,ip_address,owner_id,department,criticality_level,status) VALUES(1,'Lab','Server','192.0.2.1',3,'Lab','High','Active')")
        rt.db().commit()
    clients = {s:app.test_client() for s,app in apps.items()}
    calls = []
    failures = set()

    class Reply:
        def __init__(self, data, code=200): self.data,self.status_code=data,code
        def json(self): return self.data

    def dependency(method,url,json=None,headers=None,timeout=None):
        path = urlsplit(url).path
        calls.append(path)
        if path in failures:
            return Reply({'message':'Controlled dependency outage'},503)
        if path.endswith('/internal/verify'):
            user=users.get(json['token'])
            return Reply({'data':user} if user else {'message':'Invalid token'},200 if user else 401)
        if path.endswith('/internal/logs') or path.endswith('/internal/notifications'):
            return Reply({'data':{'saved':True}},201)
        if '/internal/users/' in path:
            user=next((u for u in users.values() if u['id']==int(path.rsplit('/',1)[1])),None)
            return Reply({'data':user} if user else {'message':'Missing user'},200 if user else 404)
        if '/internal/assets/' in path:
            return Reply({'data':{'id':1,'status':'Active','owner_id':3}})
        if path.endswith('/incidents'):
            return Reply(clients['incidents'].get(path,headers=headers).json)
        if '/incidents/' in path:
            result=clients['incidents'].get(path,headers=headers)
            return Reply(result.json,result.status_code)
        table=path.rsplit('/',1)[1]
        if table in ('users','assets','threats','logs','vulnerabilities'):
            with apps['reports'].app_context():
                return Reply({'data':[dict(r) for r in rt.db().execute(f'SELECT * FROM {table}')]})
        raise AssertionError('Unexpected HTTP dependency '+url)
    monkeypatch.setattr(rt.requests,'request',dependency)

    def request(service,method='GET',path=None,data=None,role='admin'):
        return clients[service].open('/charbel-faddoul'+(path or '/'+service),method=method,
            json=data,headers={'Authorization':'Bearer '+role} if role else {})

    def incident(**changes):
        data=dict(title='Fixture incident',description='Lab',category='Malware',severity='High',asset_id=1)
        data.update(changes)
        return request('incidents','POST',data=data)

    def playbook(**changes):
        data=dict(name='Lab response',description='Fixture',incident_category='Malware',severity='High')
        data.update(changes)
        return request('playbooks','POST',data=data)
    yield SimpleNamespace(apps=apps,request=request,incident=incident,playbook=playbook,
                          failures=failures,calls=calls,users=users)
