"""Durable per-sampling-unit identity, independent of identical wire content.

The sender is injected. This module neither reads credentials nor binds a live
HTTP transport. A production sampler must also enforce pacing/cooldown policy.
"""
import json
import math
import sqlite3
import threading
from pathlib import Path

from qamc.common import sha, canonical


class RetainedSamplingAttempt(RuntimeError):
    pass


def validate_public_request(body):
    allowed = {'model', 'messages', 'temperature', 'max_tokens', 'stream', 'stream_options'}
    if not isinstance(body, dict) or set(body) - allowed:
        raise ValueError('Only public wire fields; no authentication/replicate metadata')
    if not isinstance(body.get('model'), str) or not body['model']:
        raise ValueError('Explicit model identity required')
    temperature = body.get('temperature')
    if type(temperature) not in (int, float) or not math.isfinite(temperature) or not 0 <= temperature <= 2:
        raise ValueError('Explicit finite sampling temperature')
    if type(body.get('max_tokens')) is not int or body['max_tokens'] <= 0:
        raise ValueError('Explicit positive output cap')
    messages = body.get('messages')
    if not isinstance(messages, list) or not messages:
        raise ValueError('Native message array required, not serialized chat text')
    for message in messages:
        if set(message) != {'role', 'content'} or message['role'] not in {'system', 'user', 'assistant'} or not isinstance(message['content'], str):
            raise ValueError('Native text message contract')


def sampling_key(unit):
    if set(unit) != {'protocol_sha256', 'root_id', 'method', 'replicate', 'stage'}:
        raise ValueError('Frozen protocol/root/method/replicate/stage required')
    if type(unit['replicate']) is not int or unit['replicate'] < 0:
        raise ValueError('Invalid replicate identity')
    if any(not isinstance(unit[k], str) or not unit[k] for k in ('protocol_sha256', 'root_id', 'method', 'stage')):
        raise ValueError('Missing sampling identity')
    return sha(unit)


class SamplingJournal:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.path, check_same_thread=False, timeout=10)
        self.db.execute('CREATE TABLE IF NOT EXISTS samples (unit_key TEXT PRIMARY KEY, unit_json TEXT NOT NULL, request_sha TEXT NOT NULL, request_json TEXT NOT NULL, status TEXT NOT NULL, response_json TEXT, error_type TEXT)')
        self.db.commit()

    def perform(self, unit, request, sender):
        validate_public_request(request)
        # Freeze the caller's dictionaries before a concurrent caller can edit
        # them, while preserving the native message roles and exact strings.
        unit, request = json.loads(canonical(unit)), json.loads(canonical(request))
        key, digest = sampling_key(unit), sha(request)
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            row = self.db.execute('SELECT request_sha,status,response_json FROM samples WHERE unit_key=?', (key,)).fetchone()
            if row:
                self.db.commit()
                if row[0] != digest:
                    raise ValueError('Same sampling unit changed model input')
                if row[1] == 'COMPLETE':
                    return {'response': json.loads(row[2]), 'cache_hit': True, 'sample_key': key}
                raise RetainedSamplingAttempt('Existing ' + row[1] + '; do not resend this unit')
            # Claim before the callback. Another process cannot silently send
            # the same unit; distinct replicates intentionally share wire hash.
            self.db.execute('INSERT INTO samples VALUES (?,?,?,?,?,?,?)',
                            (key, canonical(unit), digest, canonical(request), 'STARTED_DELIVERY_UNKNOWN', None, None))
            self.db.commit()
        try:
            result = sender(request)
        except Exception as exc:
            with self.lock:
                self.db.execute('UPDATE samples SET status=?,error_type=? WHERE unit_key=?',
                                ('FAILED_DELIVERY_UNKNOWN', type(exc).__name__, key))
                self.db.commit()
            raise
        allowed = {'answer', 'model', 'usage', 'finish_reason', 'id'}
        wire_unchanged = sha(request) == digest
        complete = (wire_unchanged and isinstance(result, dict) and not set(result) - allowed
                    and isinstance(result.get('answer'), str) and bool(result['answer'])
                    and result.get('finish_reason') == 'stop')
        # Preserve visible allowed fields only; provider-internal reasoning or
        # arbitrary headers must not enter the response cache.
        visible = {k: v for k, v in result.items() if k in allowed} if isinstance(result, dict) else None
        with self.lock:
            self.db.execute('UPDATE samples SET status=?,response_json=? WHERE unit_key=?',
                ('COMPLETE' if complete else 'REQUEST_MUTATED_BY_SENDER' if not wire_unchanged else 'COMPLETION_CONTRACT_ERROR',
                 canonical(visible) if visible is not None else None, key))
            self.db.commit()
        if not complete:
            raise RetainedSamplingAttempt('Completed callback lacks a successful visible-response contract')
        return {'response': visible, 'cache_hit': False, 'sample_key': key}

    def close(self):
        self.db.close()
