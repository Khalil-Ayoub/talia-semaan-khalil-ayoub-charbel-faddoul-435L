import pytest
from common import runtime as rt


@pytest.mark.parametrize('score',[0,10])
def test_vulnerabilities_accept_score_boundaries(api,score):
    result=api.vulnerability(api.asset()['id'],cvss_score=score)
    assert result.status_code==201
    assert result.json['data']['cvss_score']==score


@pytest.mark.parametrize('score',[-0.01,10.01,True,float('nan'),float('inf'),'8.5'])
def test_vulnerabilities_reject_invalid_scores(api,score):
    assert api.vulnerability(api.asset()['id'],cvss_score=score).status_code==400
    assert api.request('vulnerabilities').json['data']==[]


def test_vulnerabilities_missing_asset_and_invalid_cve(api):
    assert api.vulnerability(999).status_code==404
    assert api.vulnerability(api.asset()['id'],cve_identifier='CVE-WRONG').status_code==400


def test_vulnerabilities_ordered_lifecycle_and_resolution_date(api):
    vid=api.vulnerability(api.asset()['id']).json['data']['id']
    assert api.request('vulnerabilities','PUT',f'/{vid}',{'status':'Closed'},role='analyst').status_code==400
    for status in ('Under Investigation','In Progress','Resolved','Closed'):
        response=api.request('vulnerabilities','PUT',f'/{vid}',{'status':status},role='analyst')
        assert response.status_code==200
    assert response.json['data']['resolution_date']
    assert api.request('vulnerabilities','PUT',f'/{vid}',{'status':'Open'},role='analyst').status_code==400


def test_vulnerabilities_oversized_search_id_raises_before_sqlite(api):
    with pytest.raises(rt.APIError,match='integer between'):
        rt.positive_id(2**63,'asset_id')
    assert api.request('vulnerabilities',suffix='/search',query={'asset_id':str(2**63)}).status_code==400
