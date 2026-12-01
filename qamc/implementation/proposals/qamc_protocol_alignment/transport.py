"""Native-message HTTP sampling, separate from legacy payload-based caches.

Only the frozen sampling unit is reusable. Equal wire bodies for distinct
replicates deliberately reach HTTP independently; failed units are never retried.
"""
import json
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from qamc.common import canonical, sha, token_estimate
from qamc.transport_helpers import NoRedirect, atomic_json, read_reference, sanitize
from .sampling import SamplingJournal, sampling_key, validate_public_request


class SamplingTransportError(RuntimeError):
    pass


def numeric_usage(value):
    # Token accounting is metadata. Never retain arbitrary provider reasoning.
    if not isinstance(value, dict):
        return None
    result = {k: value[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')
              if type(value.get(k)) is int and value[k] >= 0}
    return result if len(result) == 3 else None


class DispatchControl:
    """Persistent pacing and five-minute cooldown, shared by local connections."""
    def __init__(self, path, spacing=3.1, clock=None, sleep=None):
        if spacing < 3.1:
            raise ValueError('Dispatch interval must be at least 3.1 seconds')
        self.clock, self.sleep = clock or time.time, sleep or time.sleep
        self.spacing, self.lock = spacing, threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self.db.execute('CREATE TABLE IF NOT EXISTS dispatch (id INTEGER PRIMARY KEY, next_at REAL, cooldown_until REAL, hard_stop TEXT)')
        self.db.execute('INSERT OR IGNORE INTO dispatch VALUES (1,0,0,NULL)')
        self.db.commit()

    def wait(self, stopped=lambda: False):
        while True:
            if stopped():
                raise SamplingTransportError('operator_stop_no_dispatch')
            with self.lock:
                self.db.execute('BEGIN IMMEDIATE')
                nxt, cool, hard = self.db.execute('SELECT next_at,cooldown_until,hard_stop FROM dispatch WHERE id=1').fetchone()
                now = self.clock()
                delay = max(nxt, cool) - now
                if hard:
                    self.db.commit()
                    raise SamplingTransportError('retained_quota_or_auth_stop_no_dispatch')
                if delay <= 0:
                    self.db.execute('UPDATE dispatch SET next_at=? WHERE id=1', (now + self.spacing,))
                    self.db.commit()
                    return
                self.db.commit()
            self.sleep(min(delay, 0.25))

    def cooldown(self):
        with self.lock:
            self.db.execute('UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1', (self.clock() + 300,))
            self.db.commit()

    def stop(self, reason):
        with self.lock:
            self.db.execute('UPDATE dispatch SET hard_stop=? WHERE id=1', (reason,))
            self.db.commit()

    def close(self):
        self.db.close()


class NativeSampler:
    MAX_INPUT_TOKENS_ESTIMATE = 32768

    def __init__(self, root, manifest, *, config=None, opener=None, clock=None, sleep=None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest = json.loads(canonical(manifest))
        self.protocol = self.manifest['protocol']
        self.protocol_hash = sha(self.protocol)
        self.units = {}
        for row in self.manifest['units']:
            unit, request = row['unit'], row['request']
            validate_public_request(request)
            if unit['protocol_sha256'] != self.protocol_hash:
                raise ValueError('Protocol identity mismatch')
            key = sampling_key(unit)
            if key in self.units:
                raise ValueError('Duplicate frozen sampling unit')
            if request['model'] != self.protocol['model']:
                raise ValueError('Unfrozen model alias')
            if request.get('stream') is not True or request.get('stream_options') != {'include_usage': True}:
                raise ValueError('Streaming usage required')
            stage = self.protocol['stages'][unit['stage']]
            if request['temperature'] != stage['temperature'] or request['max_tokens'] != stage['max_tokens']:
                raise ValueError('Unfrozen stage sampling configuration')
            if (len(canonical(request['messages']).encode()) > 2_000_000
                    or token_estimate(canonical(request['messages'])) > self.MAX_INPUT_TOKENS_ESTIMATE):
                raise ValueError('Input capacity gate; no truncation or dispatch')
            self.units[key] = row
        self.config, self.reference_sha = read_reference() if config is None else (config, 'offline_fixture')
        if not self.config['base_url'].startswith('https://'):
            raise ValueError('HTTPS required')
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        concurrency = self.protocol['concurrency']
        if type(concurrency) is not int or not 1 <= concurrency <= 8:
            raise ValueError('Concurrency must be between 1 and 8')
        self.slots = threading.BoundedSemaphore(concurrency)
        self.control = DispatchControl(self.root / 'dispatch.sqlite', self.protocol['spacing_seconds'], clock, sleep)
        self.journal = SamplingJournal(self.root / 'samples.sqlite')

    def perform(self, unit, request):
        row = self.units.get(sampling_key(unit))
        if row is None or row != {'unit': unit, 'request': request}:
            raise ValueError('Unit/request is not in frozen manifest')
        with self.slots:
            return self.journal.perform(unit, request, lambda body: self._send(unit, body))

    def _send(self, unit, public):
        key = sampling_key(unit)
        self.control.wait(lambda: (self.root / 'STOP').exists())
        record = {'unit': unit, 'request_sha256': sha(public), 'status': 'PENDING_DELIVERY_UNKNOWN',
                  'reference_config_sha256': self.reference_sha, 'usage': None,
                  'started_unix': time.time(), 'automatic_retries': 0}
        folder = self.root / 'visible' / key
        atomic_json(folder / 'request.json', public)
        atomic_json(folder / 'record.json', record)
        body = {**public, **{k: self.config[k] for k in ('app', 'quota_id', 'user_id', 'access_key')}}
        request = urllib.request.Request(self.config['base_url'].rstrip('/') + '/chat/completions',
            data=canonical(body).encode(), method='POST', headers={
                'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self.config['api_key']})
        parts, models, finish, usage, response_id, done = [], set(), None, None, None, False
        started = time.monotonic()
        try:
            with self.opener.open(request, timeout=600) as response:
                record['http_status'] = response.status
                for line in response:
                    if time.monotonic() - started > 1200:
                        raise SamplingTransportError('stream_observation_limit')
                    if not line.startswith(b'data:'):
                        continue
                    data = line[5:].strip()
                    if data == b'[DONE]':
                        done = True
                        break
                    if not data:
                        continue
                    chunk = json.loads(data)
                    if chunk.get('error'):
                        error = str(chunk['error']).lower()
                        if any(word in error for word in ('insufficient_quota', 'quota exceeded', 'invalid_api_key', 'authentication', 'insufficient balance')):
                            self.control.stop('quota_or_auth')
                            raise SamplingTransportError('quota_or_auth')
                        raise SamplingTransportError('stream_in_band_error')
                    if chunk.get('model'):
                        models.add(chunk['model'])
                    response_id = chunk.get('id') or response_id
                    if chunk.get('usage') is not None:
                        usage = numeric_usage(chunk['usage'])
                    for choice in chunk.get('choices') or []:
                        if choice.get('index', 0) != 0 or (choice.get('delta') or {}).get('tool_calls'):
                            raise SamplingTransportError('unexpected_choice_or_tool')
                        content = (choice.get('delta') or {}).get('content')
                        if content is not None:
                            if not isinstance(content, str) or finish is not None:
                                raise SamplingTransportError('invalid_content_after_finish')
                            parts.append(content)
                        if choice.get('finish_reason') is not None:
                            if finish is not None:
                                raise SamplingTransportError('duplicate_finish')
                            finish = choice['finish_reason']
            if not done:
                raise SamplingTransportError('stream_missing_done')
            if models != {public['model']}:
                raise SamplingTransportError('model_alias_mismatch')
            if finish != 'stop':
                raise SamplingTransportError('finish_' + str(finish))
            if not ''.join(parts).strip():
                raise SamplingTransportError('empty_answer')
            record['status'] = 'OK'
        except urllib.error.HTTPError as exc:
            record.update(status='HTTP_ERROR', http_status=exc.code, error='http_' + str(exc.code))
            # Do not export potentially private upstream error bodies/headers.
            private_error = exc.read(65536).decode(errors='replace').lower()
            if exc.code in (401, 403) or any(word in private_error for word in
                    ('insufficient_quota', 'quota exceeded', 'insufficient balance', 'invalid_api_key')):
                self.control.stop('quota_or_auth')
            else:
                self.control.cooldown()
            raise SamplingTransportError(record['error']) from None
        except Exception as exc:
            error = str(exc) if isinstance(exc, SamplingTransportError) else type(exc).__name__
            record.update(status='KNOWN_LENGTH_FAILURE' if error == 'finish_length' and done
                          else 'FAILED_DELIVERY_UNKNOWN', error=error)
            if record['error'] != 'quota_or_auth':
                self.control.cooldown()
            raise SamplingTransportError(record['error']) from None
        finally:
            visible = {'answer': ''.join(parts), 'model': next(iter(models)) if len(models) == 1 else None,
                       'usage': usage, 'id': response_id, 'finish_reason': finish}
            visible = sanitize(visible, self.config)
            record.update(usage=usage, returned_models=sorted(models), finish_reason=finish,
                          received_done=done, elapsed_seconds=round(time.monotonic() - started, 4))
            atomic_json(folder / 'response.json', visible)
            atomic_json(folder / 'record.json', record)
        return visible

    def close(self):
        self.journal.close()
        self.control.close()
