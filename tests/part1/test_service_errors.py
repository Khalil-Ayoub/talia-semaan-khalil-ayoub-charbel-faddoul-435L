import pytest
import requests

from common import runtime as rt


@pytest.mark.parametrize('service',['assets','threats','vulnerabilities'])
@pytest.mark.parametrize('role,status',[(None,401),('invalid',401),('employee',403)])
def test_service_authentication_errors(api,service,role,status):
    response=api.request(service,role=role)
    assert response.status_code==status
    assert response.json['status']=='error'


@pytest.mark.parametrize('service',['assets','threats','vulnerabilities'])
def test_service_missing_record(api,service):
    assert api.request(service,suffix='/999').status_code==404


@pytest.mark.parametrize('service',['assets','threats','vulnerabilities'])
def test_service_500_hides_internal_details(api,monkeypatch,service):
    def fail(*args,**kwargs):raise RuntimeError('Sensitive diagnostic detail')
    monkeypatch.setattr('part1.app.fetch',fail)
    response=api.request(service,suffix='/1')
    assert response.status_code==500
    assert response.json=={'status':'error','message':'Internal server error'}
    assert 'Sensitive diagnostic detail' not in response.text


@pytest.mark.parametrize('service',['assets','threats','vulnerabilities'])
def test_service_dependency_outage_returns_503(api,monkeypatch,service):
    def unavailable(*args,**kwargs):raise requests.Timeout('Controlled dependency outage')
    monkeypatch.setattr(rt.requests,'request',unavailable)
    assert api.request(service).status_code==503


@pytest.mark.parametrize('service',['assets','threats','vulnerabilities'])
def test_service_configurable_docker_address(api,monkeypatch,service):
    monkeypatch.setenv(service.upper()+'_BASE_URL',f'http://{service}:9000/')
    assert rt.url(service,'/search')==f'http://{service}:9000/khalil-ayoub/search'
