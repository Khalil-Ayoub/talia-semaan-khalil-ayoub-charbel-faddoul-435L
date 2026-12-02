import pytest
from common import runtime as rt


@pytest.mark.parametrize('service',['incidents','reports','playbooks'])
def test_service_auth_forbidden_missing_and_dependency_503(api,service):
    path='/reports/summary' if service=='reports' else '/'+service
    assert api.request(service,path=path,role=None).status_code==401
    denied_role='employee' if service!='incidents' else 'analyst'
    assert api.request(service,path=path,role=denied_role).status_code==403
    assert api.request(service,path='/not-a-route').status_code==404
    api.failures.add('/talia-semaan/internal/verify')
    result=api.request(service,path=path)
    assert result.status_code==503 and result.json['status']=='error'


@pytest.mark.parametrize('service',['incidents','reports','playbooks'])
def test_service_unexpected_error_safe_500(api,service,monkeypatch):
    def fail(*args,**kwargs): raise RuntimeError('private fixture details must not escape')
    target={'incidents':'part3.incidents.rows','reports':'part3.reports.ReportService.generate',
            'playbooks':'part3.playbooks.rows'}[service]
    monkeypatch.setattr(target,fail)
    path='/reports/summary' if service=='reports' else '/'+service
    result=api.request(service,path=path)
    assert result.status_code==500
    assert result.json=={'status':'error','message':'Internal server error'}
