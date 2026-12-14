"""Charbel Faddoul: transparent incident trend and response-time calculations."""
from collections import Counter
from datetime import datetime, timezone
from common.runtime import APIError


# Parse an ISO-8601 timestamp that includes a timezone and convert it to UTC.
def timestamp(value):
    if not isinstance(value, str):
        raise ValueError('Timestamp must be text')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Timestamp must include timezone')
    # Normalize offsets before grouping calendar days or subtracting timestamps.
    return parsed.astimezone(timezone.utc)


# Calculate incidents per UTC day and category, distinct assets, unassigned count and mean resolution hours.
def incident_analytics(records):
    days, categories = Counter(), Counter()
    response_hours = []
    unresolved = unassigned = 0
    assets = set()
    try:
        for row in records:
            created = timestamp(row['creation_date'])
            days[created.date().isoformat()] += 1
            categories[row['category']] += 1
            if row.get('asset_id') is not None:
                assets.add(row['asset_id'])
            unassigned += row.get('assigned_analyst_id') is None
            if row['status'] in ('Resolved', 'Closed') and row.get('resolution_date'):
                hours = (timestamp(row['resolution_date'])-created).total_seconds()/3600
                if hours < 0:
                    raise ValueError('Resolution predates creation')
                response_hours.append(hours)
            else:
                unresolved += 1
    except (KeyError, TypeError, ValueError) as error:
        raise APIError('Dependency returned invalid analytics data', 503) from error
    # Include the sample count; no resolved samples means an unknown mean (null).
    return {'incidents_by_utc_day': dict(sorted(days.items())),
            'incidents_by_category': dict(sorted(categories.items())),
            'distinct_affected_assets': len(assets), 'unassigned_incidents': unassigned,
            'without_measured_resolution': unresolved,
            'resolution_sample_count': len(response_hours),
            'mean_resolution_hours': round(sum(response_hours)/len(response_hours), 4) if response_hours else None,
            'source': 'authorized incidents service HTTP API', 'timezone': 'UTC'}
