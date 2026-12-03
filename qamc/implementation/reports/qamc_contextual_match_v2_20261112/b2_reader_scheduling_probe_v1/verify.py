"""Verify both public artifacts from private physical reader receipts without network access."""
import json
import sys

from registered_probe import HERE, PIN, REG, check, inventory, markdown, read, registration, results, sha


def offline(event, _args):
    if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo'):
        raise RuntimeError('Offline receipt verification')


def verify():
    sys.addaudithook(offline)
    pin = read(PIN)
    check(pin == json.loads(json.dumps(inventory())) and sha(pin) == read(REG)['freeze']
          and registration(pin) == read(REG), 'Registration changed')
    # The frozen Python schedule uses tuples; its on-disk JSON representation uses lists.
    out = results(pin)
    check(out == read(HERE/'RESULTS.json') and markdown(out) == (HERE/'README.md').read_text(),
          'Result or interpretation differs from physical receipts')
    print('Verified registration, every physical call, decisions, timing, usage and both reports.')


if __name__ == '__main__':
    verify()
