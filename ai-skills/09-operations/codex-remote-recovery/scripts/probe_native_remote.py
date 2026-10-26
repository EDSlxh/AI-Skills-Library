"""Bounded ephemeral Codex probe; stdout contains allowlisted metadata only."""

import argparse
import ipaddress
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time
from urllib.parse import urlsplit


def _resolve(document, node):
    for _ in range(16):
        if not isinstance(node, dict):
            raise ValueError()
        reference = node.get('$ref')
        if reference is None:
            return node
        if not isinstance(reference, str) or not reference.startswith('#/'):
            raise ValueError()
        node = document
        for part in reference[2:].split('/'):
            node = node[part.replace('~1', '/').replace('~0', '~')]
    raise ValueError()


def _variants(document, node):
    node = _resolve(document, node)
    alternatives = node.get('anyOf', node.get('oneOf'))
    if alternatives is None:
        yield node
    elif isinstance(alternatives, list):
        for alternative in alternatives:
            yield from _variants(document, alternative)
    else:
        raise ValueError()


def _method_branch(document, name):
    found = []

    def visit(node):
        if isinstance(node, dict):
            properties = node.get('properties')
            if isinstance(properties, dict):
                method = properties.get('method')
                if isinstance(method, dict) and name in method.get('enum', []):
                    found.append(node)
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)
    visit(document)
    if len(found) != 1:
        raise ValueError()
    return found[0]


def _object_properties(document, node, supplied_keys=None):
    for variant in _variants(document, node):
        if variant.get('type') == 'object' and isinstance(variant.get('properties'), dict):
            if supplied_keys is None or set(variant.get('required', [])) <= supplied_keys:
                return variant['properties']
    raise ValueError()


def _check_wire_schema(root):
    request = json.loads((root / 'ClientRequest.json').read_text(encoding='utf-8'))
    initialize = _method_branch(request, 'initialize')['properties']['params']
    props = _object_properties(request, initialize, {'clientInfo', 'capabilities'})
    info = _object_properties(request, props['clientInfo'], {'name', 'version'})
    if any(_resolve(request, info[k]).get('type') != 'string' for k in ('name', 'version')):
        raise ValueError()
    caps = _object_properties(request, props['capabilities'], {'experimentalApi'})
    if _resolve(request, caps['experimentalApi']).get('type') != 'boolean':
        raise ValueError()
    enable = _method_branch(request, 'remoteControl/enable')['properties']['params']
    ephem = _object_properties(request, enable, {'ephemeral'})['ephemeral']
    if _resolve(request, ephem).get('type') != 'boolean':
        raise ValueError()
    status = _method_branch(request, 'remoteControl/status/read')['properties']['params']
    if not any(v.get('type') == 'null' for v in _variants(request, status)):
        raise ValueError()
    client_notification = json.loads((root / 'ClientNotification.json').read_text(encoding='utf-8'))
    initialized = _method_branch(client_notification, 'initialized')
    if not set(initialized.get('required', [])) <= {'method'}:
        raise ValueError()
    server_notification = json.loads((root / 'ServerNotification.json').read_text(encoding='utf-8'))
    changed = _method_branch(server_notification, 'remoteControl/status/changed')['properties']['params']
    status_prop = _object_properties(server_notification, changed)['status']
    states = _resolve(server_notification, status_prop).get('enum', [])
    if not {'disabled', 'connecting', 'connected', 'errored'} <= set(states):
        raise ValueError()


def preflight(cli, proxy, schema_dir):
    if not Path(cli).is_file():
        raise ValueError('CLI_NOT_FOUND')
    try:
        url = urlsplit(proxy)
        host = url.hostname
        loopback = host == 'localhost' or ipaddress.ip_address(host).is_loopback
        if (url.scheme != 'http' or not loopback or url.username is not None
                or url.password is not None or not url.port
                or url.path not in ('', '/') or url.query or url.fragment):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError('LOCAL_HTTP_PROXY_REQUIRED') from None
    root = Path(schema_dir)
    try:
        enable = json.loads((root / 'v2/NullableRemoteControlEnableParams.json').read_text(encoding='utf-8'))
        prop = enable['definitions']['RemoteControlEnableParams']['properties']['ephemeral']
        status = json.loads((root / 'v2/RemoteControlStatusReadResponse.json').read_text(encoding='utf-8'))
        states = status['definitions']['RemoteControlConnectionStatus']['enum']
        if not isinstance(prop, dict) or prop.get('type') != 'boolean' or not {'disabled', 'connecting', 'connected', 'errored'} <= set(states):
            raise ValueError()
        _check_wire_schema(root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise ValueError('CURRENT_SCHEMA_REQUIRED') from None
    return proxy.rstrip('/')


def probe(cli, proxy, timeout=48, stable_seconds=12, poll_seconds=5, emit=print):
    started = time.monotonic()
    inbox = queue.Queue()
    statuses = {'disabled', 'connecting', 'connected', 'errored'}
    connected_since = None
    connected_observations = 0
    stable = False
    reason = 'TIME_LIMIT'
    enabled = False
    last_poll = 0

    def event(kind, **fields):
        emit(dict(seconds=round(time.monotonic() - started, 2), kind=kind, **fields))

    env = os.environ.copy()
    # Remove case variants so inherited lower-case overrides cannot bypass this test.
    for key in list(env):
        if key.upper() in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY'):
            del env[key]
    for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY'):
        env[key] = proxy
    env['NO_PROXY'] = 'localhost,127.0.0.1,::1'
    process = subprocess.Popen([str(cli), 'app-server', '--listen', 'stdio://'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding='utf-8', errors='replace', env=env,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    event('started', pid=process.pid)

    def read_stdout():
        for line in process.stdout:
            try:
                msg = json.loads(line)
                if isinstance(msg, dict):
                    inbox.put(msg)
            except ValueError:
                pass
        inbox.put({'_eof': True})

    def read_stderr():
        for line in process.stderr:
            if 'failed to connect' in line and 'remote control websocket' in line:
                inbox.put({'_connection_failure': True, '_timeout_10060': '10060' in line})

    readers = [threading.Thread(target=read_stdout, daemon=True),
               threading.Thread(target=read_stderr, daemon=True)]
    for reader in readers:
        reader.start()

    def send(id, method, params):
        process.stdin.write(json.dumps(dict(id=id, method=method, params=params)) + '\n')
        process.stdin.flush()

    try:
        send(1, 'initialize', {'clientInfo': {'name': 'codex_remote_proxy_diagnostic', 'version': '1.0'},
                              'capabilities': {'experimentalApi': True}})
        while time.monotonic() - started < timeout:
            try:
                msg = inbox.get(timeout=min(0.25, max(0.01, timeout - (time.monotonic() - started))))
            except queue.Empty:
                msg = {}
            if msg.get('_eof'):
                reason = 'SERVER_EXITED'
                break
            if msg.get('_connection_failure'):
                event('connection_failure', timeout_10060=msg['_timeout_10060'])
                reason = 'REMOTE_CONNECTION_FAILURE'
                break
            if msg.get('id') in (1, 2, 3, 4) and 'error' in msg:
                error = msg['error'] if isinstance(msg['error'], dict) else {}
                code = error.get('code')
                event('rpc_error', request_id=msg['id'], code=code if isinstance(code, int) else None)
                reason = 'RPC_ERROR'
                break
            result = msg.get('result') if isinstance(msg.get('result'), dict) else {}
            if msg.get('id') == 1 and 'result' in msg:
                event('initialized')
                process.stdin.write('{"method":"initialized"}\n')
                process.stdin.flush()
                send(2, 'remoteControl/status/read', None)
            if msg.get('id') == 2:
                initial = result.get('status')
                if initial not in statuses:
                    reason = 'UNKNOWN_INITIAL_STATUS'
                    break
                event('initial_status', status=initial)
                if initial in ('connected', 'connecting'):
                    reason = 'EXISTING_REMOTE_STATE'
                    break
                send(3, 'remoteControl/enable', {'ephemeral': True})
            if msg.get('id') == 3 and 'result' in msg:
                enabled = True
                event('ephemeral_enable_accepted')
            params = msg.get('params') if isinstance(msg.get('params'), dict) else {}
            status = result.get('status') if msg.get('id') == 4 else None
            if msg.get('method') == 'remoteControl/status/changed':
                status = params.get('status')
            now = time.monotonic()
            if enabled and status is not None:
                if status not in statuses:
                    reason = 'UNKNOWN_STATUS'
                    break
                event('status', status=status)
                if status == 'connected':
                    if connected_since is None:
                        connected_since = now
                    connected_observations += 1
                else:
                    connected_since = None
                    connected_observations = 0
            if enabled and now - last_poll >= poll_seconds:
                send(4, 'remoteControl/status/read', None)
                last_poll = now
            if connected_since is not None and now - connected_since >= stable_seconds and connected_observations >= 3:
                stable = True
                reason = 'STABLE_CONNECTED'
                break
    except (OSError, ValueError):
        reason = 'LOCAL_IO_ERROR'
    finally:
        if process.poll() is None:
            try:
                process.stdin.close()
            except OSError:
                pass
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        for reader in readers:
            reader.join(timeout=1)
        for stream in (process.stdout, process.stderr):
            stream.close()
        event('stopped', pid=process.pid, returncode=process.returncode)
    # An abnormal shutdown cannot be reported as a fully passing probe.
    passed = stable and process.returncode == 0
    summary = dict(kind='summary', result='PASS' if passed else 'NOT_PASSED',
                   reason=reason, stable_connected=stable, pid=process.pid,
                   process_exited=process.poll() is not None, phone_tested=False)
    emit(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', required=True, help='Current installed Codex CLI executable')
    parser.add_argument('--proxy', required=True, help='Credential-free local HTTP proxy URL')
    parser.add_argument('--schema-dir', required=True, help='Fresh schema exported by the same CLI')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check-only', action='store_true', help='Validate inputs; do not start Codex')
    mode.add_argument('--execute', action='store_true', help='Authorized ephemeral connection test')
    parser.add_argument('--timeout', type=int, default=48, choices=range(15, 61), metavar='15..60')
    args = parser.parse_args()
    try:
        proxy = preflight(args.cli, args.proxy, args.schema_dir)
    except ValueError as error:
        print(json.dumps({'kind': 'preflight', 'result': 'BLOCKED', 'reason': str(error)}))
        return 2
    if args.check_only:
        print(json.dumps({'kind': 'preflight', 'result': 'PASS', 'native_started': False}))
        return 0
    try:
        summary = probe(args.cli, proxy, timeout=args.timeout,
                        emit=lambda row: print(json.dumps(row), flush=True))
    except OSError:
        print(json.dumps({'kind': 'start', 'result': 'BLOCKED', 'reason': 'CLI_START_FAILED'}))
        return 2
    return 0 if summary['result'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
