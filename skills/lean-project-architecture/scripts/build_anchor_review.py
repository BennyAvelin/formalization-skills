#!/usr/bin/env python3
"""Render exact selected Lean files as an offline, version-bound review packet."""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

ASSET = Path(__file__).resolve().parent.parent / 'assets/anchor-review.html'
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]*\Z')
AUDIT_LABELS = {'pending': 'Audit pending', 'pass': 'Audit reports PASS',
                'changes_requested': 'Audit requests changes'}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_selected(root: Path, value: object) -> tuple[str, bytes]:
    if not isinstance(value, str) or not value:
        raise ValueError('each selected file needs a relative path')
    relative = Path(value)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('selected paths must be relative and stay inside the source root')
    resolved = (root / relative).resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError('selected file escapes the source root or is not a file')
    data = resolved.read_bytes()
    text = data.decode('utf-8')
    if '\0' in text:
        raise ValueError('selected files must be UTF-8 text without null bytes')
    return relative.as_posix(), data


def string(record: dict, key: str, default: str = '') -> str:
    value = record.get(key, default)
    if not isinstance(value, str):
        raise ValueError(key + ' must be text')
    return value


def load_packet(packet_path: Path, source_root: Path) -> tuple[dict, dict[str, bytes]]:
    root = source_root.resolve(strict=True)
    packet = json.loads(packet_path.read_bytes())
    if not isinstance(packet, dict) or not isinstance(packet.get('items'), list) or not packet['items']:
        raise ValueError('packet must contain a nonempty items list')
    result = {'schema_version': 1}
    for key in ['title', 'context', 'source_version', 'lean_toolchain', 'dependency_version']:
        result[key] = string(packet, key)
    if not all(result[key].strip() for key in ['title', 'source_version', 'lean_toolchain']):
        raise ValueError('title, source_version and lean_toolchain are required')
    items, files, ids, names, paths = [], {}, set(), set(), set()
    for entry in packet['items']:
        if not isinstance(entry, dict):
            raise ValueError('each item must be an object')
        item = {key: string(entry, key) for key in
                ['id', 'name', 'kind', 'source_label', 'source_statement', 'explanation']}
        if not IDENTIFIER.fullmatch(item['id']) or not item['name']:
            raise ValueError('each item needs a safe stable id and declaration name')
        if item['kind'] not in ['definition', 'theorem']:
            raise ValueError('item kind must be definition or theorem')
        path, data = read_selected(root, entry.get('file'))
        if item['id'] in ids or item['name'] in names or path in paths:
            raise ValueError('item ids, declaration names and declaration file paths must be unique')
        ids.add(item['id']); names.add(item['name']); paths.add(path)
        if path in files and files[path] != data:
            raise ValueError('an input changed while capturing the snapshot')
        files[path] = data
        item.update(file=path, code=data.decode('utf-8'), code_sha256=digest(data),
                    bytes_b64=base64.b64encode(data).decode('ascii'))
        uses = entry.get('uses', [])
        if not isinstance(uses, list) or any(not isinstance(x, str) for x in uses):
            raise ValueError('uses must be a list of item ids')
        item['uses'] = uses
        audit = entry.get('audit', {})
        if not isinstance(audit, dict) or not isinstance(audit.get('status', 'pending'), str) or audit.get('status', 'pending') not in AUDIT_LABELS:
            raise ValueError('invalid reported audit status')
        item['audit'] = {'status': audit.get('status', 'pending')}
        if 'reviewed_inputs_sha256' in audit:
            item['audit']['reviewed_inputs_sha256'] = string(audit, 'reviewed_inputs_sha256')
        if audit.get('file'):
            audit_path, audit_data = read_selected(root, audit['file'])
            if audit_path in files and files[audit_path] != audit_data:
                raise ValueError('an input changed while capturing the snapshot')
            files[audit_path] = audit_data
            item['audit'].update(file=audit_path, sha256=digest(audit_data),
                                 text=audit_data.decode('utf-8'))
        elif item['audit']['status'] != 'pending':
            raise ValueError('a reported audit verdict requires its report file')
        items.append(item)
    for item in items:
        if any(ref not in ids for ref in item['uses']):
            raise ValueError('uses refers to an item missing from the packet')
    inputs = dict(result)
    inputs['items'] = [{key: value for key, value in item.items() if key != 'audit'} for item in items]
    inputs_bytes = json.dumps(inputs, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()
    result['review_inputs_sha256'] = digest(inputs_bytes)
    for item in items:
        audit = item['audit']
        if audit['status'] != 'pending' and audit.get('reviewed_inputs_sha256') != result['review_inputs_sha256']:
            raise ValueError('reported audit verdict must bind the current review_inputs_sha256; regenerate the review')
    result['items'] = items
    identity = json.dumps(result, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()
    result['snapshot_id'] = digest(identity)
    return result, files


def source_archive(snapshot: dict, files: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    entries = {'review-snapshot.json': json.dumps(snapshot, ensure_ascii=False, indent=2).encode()}
    entries.update({'source/' + path: data for path, data in files.items()})
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path, data in sorted(entries.items()):
            entry = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return output.getvalue()


def render(snapshot: dict, files: dict[str, bytes]) -> str:
    esc = lambda value: html.escape(str(value), quote=True)
    by_id = {item['id']: item for item in snapshot['items']}
    cards, navigation = [], []
    for item in snapshot['items']:
        key = esc(item['id'])
        label = 'Definition' if item['kind'] == 'definition' else 'Main statement'
        navigation.append('<a class="nav-entry" href="#item-' + key + '" data-item="' + key + '">'
                          '<span class="nav-kind">' + label + '</span><strong>' + esc(item['name']) + '</strong></a>')
        uses = ''.join('<button class="dependency" data-target="' + esc(ref) + '">' +
                       esc(by_id[ref]['name']) + '</button>' for ref in item['uses'])
        source = ''
        if item['source_label'] or item['source_statement']:
            source = '<div class="mathematics"><strong>' + esc(item['source_label'] or 'Mathematical source') + \
                     '</strong><p>' + esc(item['source_statement']) + '</p></div>'
        explanation = '<p class="explanation">' + esc(item['explanation']) + '</p>' if item['explanation'] else ''
        audit = item['audit']
        audit_details = ''
        if 'text' in audit:
            audit_details = '<details class="audit-report"><summary>Read audit report</summary><pre>' + \
                            esc(audit['text']) + '</pre></details>'
        code_lines = item['code'].splitlines()
        gutter = '\n'.join(str(i) for i in range(1, len(code_lines) + 1))
        proof_label = '<span class="proof-state">Proof not assessed</span>' if item['kind'] == 'theorem' else ''
        cards.append('<section class="review-card" id="item-' + key + '" data-item="' + key + '">'
          '<div class="card-top"><span class="kind">' + label + '</span>' + proof_label +
          '<span class="audit-state ' + esc(audit['status']) + '">' + AUDIT_LABELS[audit['status']] + '</span></div>'
          '<h2>' + esc(item['name']) + '</h2>' + source + explanation +
          ('<div class="dependencies"><span>Uses</span>' + uses + '</div>' if uses else '') +
          '<div class="file-bar"><code>' + esc(item['file']) + '</code><button class="download-code" data-item="' + key + '">Download exact file</button></div>'
          '<div class="code-block"><pre class="line-numbers" aria-hidden="true">' + gutter + '</pre><pre class="lean-code"><code>' + esc(item['code']) + '</code></pre></div>' +
          audit_details + '<div class="decision"><label>My decision<select class="decision-input" data-item="' + key + '">'
          '<option value="pending">Pending</option><option value="approve">Approve this exact code</option>'
          '<option value="changes_requested">Request changes</option></select></label>'
          '<label class="comment-label">Comment<textarea class="comment-input" data-item="' + key + '" rows="2" placeholder="An assumption, definition or quantifier to revisit…"></textarea></label></div>'
          '<details class="identity"><summary>Source identity</summary><code>SHA-256 ' + esc(item['code_sha256']) + '</code></details></section>')
    payload = dict(snapshot)
    payload['archive_b64'] = base64.b64encode(source_archive(snapshot, files)).decode('ascii')
    data = json.dumps(payload, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    values = {'TITLE': esc(snapshot['title']), 'CONTEXT': esc(snapshot['context']),
              'SOURCE_VERSION': esc(snapshot['source_version']), 'TOOLCHAIN': esc(snapshot['lean_toolchain']),
              'DEPENDENCY_VERSION': esc(snapshot['dependency_version']), 'SNAPSHOT': esc(snapshot['snapshot_id'][:12]),
              'COUNT': str(len(snapshot['items'])), 'NAV': ''.join(navigation), 'CARDS': ''.join(cards), 'DATA': data}
    return re.sub(r'@@([A-Z_]+)@@', lambda match: values[match[1]], ASSET.read_text())


def build(packet_path: Path, source_root: Path, output: Path) -> dict:
    snapshot, files = load_packet(packet_path, source_root)
    protected = {packet_path.resolve(), ASSET.resolve()}
    protected.update((source_root / path).resolve() for path in files)
    aliases_input = output.exists() and any(path.exists() and output.samefile(path) for path in protected)
    if output.resolve() in protected or aliases_input:
        raise ValueError('output must not overwrite an input or the template')
    for path, captured in files.items():
        _, current = read_selected(source_root.resolve(), path)
        if current != captured:
            raise ValueError('an input changed while capturing the snapshot')
    document = render(snapshot, files)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent,
                                         prefix='.anchor-review-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(document)
        os.replace(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        snapshot = build(args.packet, args.source_root, args.out)
    except (OSError, ValueError, UnicodeError, KeyError) as error:
        parser.error(str(error))
    print('Built ' + str(args.out) + ': ' + str(len(snapshot['items'])) + ' review items; snapshot ' + snapshot['snapshot_id'])
    print('Review inputs SHA-256: ' + snapshot['review_inputs_sha256'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
