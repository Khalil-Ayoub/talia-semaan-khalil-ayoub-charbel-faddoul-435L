"""Reports aggregate authorized HTTP responses, never cross-service SQL."""
import os
import heapq
from collections import Counter
from flask import request
from common import runtime as rt
from part3.circuit import CircuitBreaker
from part3.analytics import incident_analytics


class ReportService:
    # Create the circuit breaker shared by all report dependency calls.
    def __init__(self):
        self.breaker = CircuitBreaker()

    # Fetch a service's records over its HTTP API through the circuit breaker and validate the list shape.
    def records(self, service):
        # Fetch live authorized data through the dependency's own circuit.
        def operation():
            records = rt.call(service, 'GET', '/' + service)
            if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
                raise rt.APIError(f'{service} returned an unsupported list contract; report cannot be calculated', 503)
            return records
        return self.breaker.run(service, operation)

    # Count records by one field and return the counts sorted by key.
    def grouped(self, records, key):
        if any(key not in row for row in records):
            raise rt.APIError(f'Dependency response lacks {key}', 503)
        return dict(sorted(Counter(row[key] for row in records).items()))

    # Return the ten records with the latest value in the given timestamp field.
    def recent(self, records, key):
        if any(not isinstance(row.get(key), str) for row in records):
            raise rt.APIError(f'Dependency response lacks timestamp {key}', 503)
        # Select the newest ten without sorting the entire activity list.
        return heapq.nlargest(10, records, key=lambda row: row[key])

    # Build the data for one report kind (summary, incidents, assets, threats, vulnerabilities, activity or analytics).
    def generate(self, kind):
        if kind == 'analytics':
            return incident_analytics(self.records('incidents'))
        if kind == 'summary':
            data = {service: self.records(service) for service in ('users', 'assets', 'incidents', 'threats', 'logs')}
            return {'users': len(data['users']), 'assets': len(data['assets']),
                'incidents': len(data['incidents']), 'threats': len(data['threats']),
                'open_incidents': sum(r['status'] == 'Open' for r in data['incidents']),
                'critical_threats': sum(r['severity'] == 'Critical' for r in data['threats']),
                'recent_activity': self.recent(data['logs'], 'timestamp')}
        records = self.records('logs' if kind == 'activity' else kind)
        result = {'total': len(records)}
        if kind in ('incidents', 'threats', 'vulnerabilities'):
            result['by_severity'] = self.grouped(records, 'severity')
        if kind in ('incidents', 'vulnerabilities'):
            result['by_status'] = self.grouped(records, 'status')
        if kind == 'assets':
            result.update(critical=sum(r['criticality_level'] == 'Critical' for r in records),
                by_type=self.grouped(records, 'asset_type'))
        if kind == 'threats':
            result.update(by_type=self.grouped(records, 'threat_type'), recent_indicators=self.recent(records, 'date_added'))
        if kind == 'vulnerabilities':
            result['critical'] = sum(r['severity'] == 'Critical' for r in records)
        if kind == 'activity':
            # Default labels are shared with the identity service.
            success = os.environ.get('PART3_LOGIN_SUCCESS_ACTION', rt.LOGIN_SUCCESS_ACTION)
            failure = os.environ.get('PART3_LOGIN_FAILURE_ACTION', rt.LOGIN_FAILURE_ACTION)
            if not success or not failure or success == failure:
                raise rt.APIError('Agree Part 2 login outcome labels and set PART3_LOGIN_SUCCESS_ACTION and PART3_LOGIN_FAILURE_ACTION', 503)
            actions = self.grouped(records, 'action')
            result.update(total_activities=len(records), login_attempts=actions.get(success, 0) + actions.get(failure, 0),
                failed_logins=actions.get(failure, 0), most_common_actions=dict(Counter(r['action'] for r in records).most_common()),
                login_action_labels={'success': success, 'failure': failure})
        return result


# Register the circuit-status route and one GET route per report kind.
def register(app, prefix):
    service = ReportService()
    # GET: show each dependency's circuit state (Administrator and Auditor).
    @app.get(prefix + '/reports/circuit-status')
    @rt.protected(rt.ADMIN, rt.AUDITOR)
    def circuit_status():
        return rt.ok(service.breaker.snapshot())

    for kind in ('summary', 'incidents', 'assets', 'threats', 'vulnerabilities', 'activity', 'analytics'):
        # Bind the loop value now so each Flask route keeps its own report kind.
        def report(kind=kind):
            if request.args:
                raise rt.APIError('Report endpoints do not accept query parameters', 400)
            try:
                return rt.ok(service.generate(kind))
            except (KeyError, TypeError, ValueError) as error:
                raise rt.APIError('Dependency returned malformed report data', 503) from error
        app.add_url_rule(prefix + '/reports/' + kind, 'reports_' + kind,
            rt.protected(rt.ADMIN, rt.AUDITOR)(report), methods=['GET'])
