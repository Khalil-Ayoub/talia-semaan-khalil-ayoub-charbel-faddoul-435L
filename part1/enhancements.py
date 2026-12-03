"""Khalil Ayoub's Sprint II additions to the existing resource services."""
from collections import defaultdict, deque
import math
import os
from threading import Lock
import time

from flask import g

from common.runtime import ANALYST, APIError, db, fetch, now, ok, prefix, protected


class WriteLimiter:
    """Bound create requests per authenticated user in this service process."""
    def __init__(self):
        self.limit = int(os.environ.get('RESOURCE_CREATE_LIMIT', '30'))
        self.window = float(os.environ.get('RESOURCE_CREATE_WINDOW_SECONDS', '60'))
        if self.limit < 1 or not math.isfinite(self.window) or self.window <= 0:
            raise ValueError('Resource create limit and window must be positive')
        self.clock = time.monotonic
        self.hits = defaultdict(deque)
        self.lock = Lock()

    def check(self, user_id):
        # Serialize expiry checks and admission so concurrent requests share a quota.
        with self.lock:
            current = self.clock()
            # Remove expired users as well as expired requests: memory stays bounded
            # by users active during one window, rather than all historical users.
            for key in list(self.hits):
                hits = self.hits[key]
                while hits and hits[0] <= current - self.window:
                    hits.popleft()
                if not hits:
                    del self.hits[key]
            hits = self.hits[user_id]
            if len(hits) >= self.limit:
                retry = max(1, math.ceil(self.window - (current - hits[0])))
                raise APIError('Create request limit exceeded; retry later', 429,
                               {'Retry-After': str(retry)})
            hits.append(current)


def register_favorites(resource):
    """Personal saved resource links; access is rechecked when listed."""
    service, app = resource.service, resource.app
    table = service + '_favorites'  # service is validated by the original factory
    base = prefix('part1') + '/' + service

    @app.post(base + '/<int:record_id>/favorite')
    @protected(ANALYST)
    def save_favorite(record_id):
        fetch(service, record_id)
        if service == 'assets':
            resource.check_related(record_id)
        db().execute(f'INSERT INTO {table}(user_id,resource_id,saved_at) VALUES(?,?,?)',
                     (g.user['id'], record_id, now()))
        db().commit()
        return ok({'resource_id': record_id, 'message': 'Favorite saved'}, 201)

    @app.get(base + '/favorites')
    @protected(ANALYST)
    def list_favorites():
        query = f'SELECT r.*, f.saved_at FROM {table} f JOIN {service} r ON r.id=f.resource_id WHERE f.user_id=?'
        parameters = [g.user['id']]
        if service == 'assets':
            # Recheck assignment so a saved link cannot retain revoked asset access.
            query += ' AND EXISTS (SELECT 1 FROM incidents i WHERE i.asset_id=r.id AND i.assigned_analyst_id=?)'
            parameters.append(g.user['id'])
        return ok([dict(row) for row in db().execute(query + ' ORDER BY r.id', parameters)])

    @app.delete(base + '/<int:record_id>/favorite')
    @protected(ANALYST)
    def remove_favorite(record_id):
        # Remove only the caller's link, even if asset access has since changed.
        cursor = db().execute(f'DELETE FROM {table} WHERE user_id=? AND resource_id=?',
                              (g.user['id'], record_id))
        if not cursor.rowcount:
            raise APIError('Favorite not found', 404)
        db().commit()
        return ok({'resource_id': record_id, 'message': 'Favorite removed'})
