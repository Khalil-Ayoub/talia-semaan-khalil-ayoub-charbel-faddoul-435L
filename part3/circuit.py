"""Small per-process circuit breaker for report business-data dependencies."""
import math
import logging
import os
from threading import Lock
import time
from common.runtime import APIError


class CircuitBreaker:
    # Read the failure threshold and cooldown from the environment and create empty per-dependency state.
    def __init__(self):
        self.threshold = int(os.environ.get('REPORT_BREAKER_FAILURES', '2'))
        self.cooldown = float(os.environ.get('REPORT_BREAKER_COOLDOWN_SECONDS', '10'))
        if self.threshold < 1 or not math.isfinite(self.cooldown) or self.cooldown <= 0:
            raise ValueError('Circuit breaker threshold and cooldown must be positive')
        self.clock = time.monotonic
        self.lock = Lock()
        self.entries = {}

    # Return a thread-safe copy of every dependency's circuit state for the status endpoint.
    def snapshot(self):
        with self.lock:
            return {key: dict(value) for key,value in self.entries.items()}

    # Run a dependency call through its circuit: fail fast when open, allow one probe after cooldown, count outages.
    def run(self, dependency, operation):
        # Track failures separately so one failed dependency does not block others.
        with self.lock:
            entry = self.entries.setdefault(dependency, {'state': 'closed', 'failures': 0, 'opened_at': None})
            if entry['state'] == 'open':
                remaining = self.cooldown - (self.clock() - entry['opened_at'])
                if remaining > 0:
                    raise APIError(f'{dependency} circuit is open; report unavailable', 503,
                                   {'Retry-After': str(max(1, math.ceil(remaining)))})
                # Holding the lock admits exactly one recovery probe after cooldown.
                entry['state'] = 'half-open'
                logging.getLogger(__name__).warning('%s circuit entered half-open', dependency)
            elif entry['state'] == 'half-open':
                raise APIError(f'{dependency} recovery probe is in progress', 503)
            probing = entry['state'] == 'half-open'
        try:
            # Release the state lock during HTTP I/O so other calls can fail fast.
            result = operation()
        except Exception as error:
            with self.lock:
                # Identity/permission failures must never be cached as outages.
                unavailable = not isinstance(error, APIError) or error.code >= 500
                if unavailable:
                    entry['failures'] += 1
                    if probing or entry['failures'] >= self.threshold:
                        entry['state'] = 'open'
                        entry['opened_at'] = self.clock()
                        logging.getLogger(__name__).warning('%s circuit opened', dependency)
                elif probing:
                    entry.update(state='closed', failures=0, opened_at=None)
            raise
        else:
            with self.lock:
                if probing:
                    logging.getLogger(__name__).warning('%s circuit recovered and closed', dependency)
                entry.update(state='closed', failures=0, opened_at=None)
            return result
