import pytest
from part3.analytics import incident_analytics
from part3.circuit import CircuitBreaker
from common.runtime import APIError


def test_reports_summary_and_new_analytics(api):
    api.incident()
    assert api.request('reports',path='/reports/summary').json['data']['incidents']==1
    result=api.request('reports',path='/reports/analytics')
    assert result.status_code==200
    data=result.json['data']
    assert data['distinct_affected_assets']==1 and data['resolution_sample_count']==0
    assert data['mean_resolution_hours'] is None


def test_reports_analytics_response_time_and_bad_timestamps():
    record=dict(category='Malware',asset_id=1,assigned_analyst_id=2,status='Resolved',
        creation_date='2026-12-01T10:00:00Z',resolution_date='2026-12-01T14:30:00+00:00')
    assert incident_analytics([record])['mean_resolution_hours']==4.5
    for value in ('bad','2026-12-01T09:00:00Z'):
        with pytest.raises(APIError):
            incident_analytics([dict(record,resolution_date=value)])
    assert incident_analytics([])['incidents_by_utc_day']=={}


def test_reports_breaker_open_half_open_and_recovery(monkeypatch):
    monkeypatch.setenv('REPORT_BREAKER_FAILURES','2')
    monkeypatch.setenv('REPORT_BREAKER_COOLDOWN_SECONDS','10')
    breaker=CircuitBreaker();clock=[100.0];breaker.clock=lambda:clock[0]
    calls=[]
    def fail():
        calls.append(1)
        raise APIError('Fixture outage',503)
    for _ in range(2):
        with pytest.raises(APIError): breaker.run('assets',fail)
    assert breaker.snapshot()['assets']['state']=='open'
    with pytest.raises(APIError): breaker.run('assets',fail)
    assert len(calls)==2
    clock[0]=110.0
    def recovered():
        assert breaker.snapshot()['assets']['state']=='half-open'
        with pytest.raises(APIError): breaker.run('assets',lambda:1)
        return [1]
    assert breaker.run('assets',recovered)==[1]
    assert breaker.snapshot()['assets']['state']=='closed'
    assert breaker.run('assets',lambda:2)==2


def test_reports_breaker_does_not_cache_denied_permissions(monkeypatch):
    monkeypatch.setenv('REPORT_BREAKER_FAILURES','1')
    breaker=CircuitBreaker()
    def forbidden(): raise APIError('Denied',403)
    with pytest.raises(APIError): breaker.run('assets',forbidden)
    assert breaker.snapshot()['assets']['state']=='closed'
