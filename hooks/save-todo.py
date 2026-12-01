#!/usr/bin/env python3
"""Stop hook: lấy các dòng `TODO: ...` trong lượt trả lời vừa xong của Claude, thêm vào Todo của m-workplace (glukus).

Quy ước viết TODO nằm ở instructions.md của plugin. Dữ liệu theo docs/features/todo.md của m-workplace:
  m-workplace-todo            {"items": [{id, text, tag, due, desc}]}
  m-workplace-todo-desc-<id>  mô tả thô của một việc
Mỗi việc đẩy được ghi vào sent.jsonl. Đẩy lỗi (mạng, key) thì việc nằm ở pending.jsonl và được đẩy lại ở lần chạy sau.
Hook không bao giờ chặn Claude: lỗi gì cũng thoát 0.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

API = os.environ.get('MW_TODO_API', 'https://glukus.io.vn/redisorj32hro32h')
CONF = Path(os.environ.get('MW_TODO_CONF', Path.home() / '.config' / 'm-workplace'))
KEY_FILE, PENDING, SENT = CONF / 'api-key', CONF / 'pending.jsonl', CONF / 'sent.jsonl'
TD_KEY, TD_DESC_KEY = 'm-workplace-todo', 'm-workplace-todo-desc-'
TAG = 'claude'

TODO_RE = re.compile(r'^\s*(?:[-*]\s+|\d+[.)]\s+)?(?:\*\*)?TODO:(?:\*\*)?\s*(.+?)\s*$')
FENCE_RE = re.compile(r'^\s*(```|~~~)')


def find_todos(text):
    """Các dòng TODO: nằm ngoài code block, giữ thứ tự, bỏ trùng."""
    out, in_code = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_code = not in_code
            continue
        m = not in_code and TODO_RE.match(line)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def is_user_prompt(entry):
    """Tin nhắn người dùng thật (không phải tool_result hay tin nhắn meta)."""
    if entry.get('type') != 'user' or entry.get('isMeta'):
        return False
    content = entry.get('message', {}).get('content')
    if isinstance(content, str):
        return True
    return isinstance(content, list) and not any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content)


def last_turn_text(transcript_path):
    """Toàn bộ chữ Claude viết từ tin nhắn cuối của người dùng tới giờ (gồm chữ xen giữa các lần gọi tool)."""
    entries = []
    with open(transcript_path, encoding='utf-8') as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except ValueError:
                pass
    parts = []
    for e in reversed(entries):
        if is_user_prompt(e):
            break
        if e.get('type') == 'assistant':
            content = e.get('message', {}).get('content')
            blocks = [content] if isinstance(content, str) else [b.get('text', '') for b in content or [] if isinstance(b, dict) and b.get('type') == 'text']
            parts[:0] = blocks
    return '\n'.join(parts)


def call(path, api_key, body=None):
    # Cloudflare trước glukus trả 403 cho User-Agent mặc định "Python-urllib", nên phải tự đặt.
    req = urllib.request.Request(API + path, headers={'X-Api-Key': api_key, 'content-type': 'application/json', 'User-Agent': 'm-workplace-hook/1.0'},
                                 data=None if body is None else json.dumps(body).encode(), method='GET' if body is None else 'POST')
    with urllib.request.urlopen(req, timeout=8) as res:
        return json.loads(res.read() or b'{}')


def push(todos, api_key):
    """Đọc danh sách mới nhất, thêm việc chưa có (so tên), ghi mô tả trước rồi mới ghi danh sách. Trả về số việc thêm."""
    raw = call('/get?key=' + urllib.parse.quote(TD_KEY), api_key).get('data') or ''
    items = json.loads(raw)['items'] if raw else []
    if not isinstance(items, list):
        raise ValueError('dữ liệu todo trên đám mây bị hỏng')
    have = {i.get('text', '').strip().lower() for i in items}
    next_id = max([int(time.time() * 1000)] + [i.get('id', 0) + 1 for i in items])  # id là mili giây tạo, không trùng
    added = []
    for t in todos:
        if t['text'].strip().lower() in have:
            continue
        have.add(t['text'].strip().lower())
        call('/set', api_key, {'key': TD_DESC_KEY + str(next_id), 'value': t['desc']})
        added.append({'id': next_id, 'text': t['text'], 'tag': TAG, 'due': '', 'desc': True})
        next_id += 1
    if added:
        call('/set', api_key, {'key': TD_KEY, 'value': json.dumps({'items': items + added}, ensure_ascii=False)})
    return len(added)


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def append_jsonl(path, rows):
    with open(path, 'a', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def main():
    data = json.load(sys.stdin)
    cwd = data.get('cwd') or os.getcwd()
    session = data.get('session_id', '')
    texts = find_todos(last_turn_text(data['transcript_path'])) if data.get('transcript_path') else []
    for t in find_todos(data.get('last_assistant_message') or ''):  # phòng khi transcript chưa kịp ghi câu cuối
        if t not in texts:
            texts.append(t)

    project = Path(cwd).name
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    # Dòng đã mở đầu bằng [tên project] (việc thuộc project khác cwd) thì giữ nguyên, không thêm tên project hiện tại.
    new = [{'text': t if t.startswith('[') else f'[{project}] {t}',
            'desc': f'{t}\n\nProject: {cwd}\nSession: {session}\nLúc: {now}\nMở lại: cd {cwd} && claude -r {session}'}
           for t in texts]
    pending = read_jsonl(PENDING)
    todos = pending + new
    if not todos:
        return

    CONF.mkdir(parents=True, exist_ok=True)
    try:
        if not KEY_FILE.exists():
            raise RuntimeError(f'thiếu API key ở {KEY_FILE}, xem README của plugin mw-todo')
        n = push(todos, KEY_FILE.read_text().strip())
    except Exception as e:  # mạng, key sai, server lỗi: giữ lại để lần sau đẩy tiếp
        PENDING.write_text(''.join(json.dumps(t, ensure_ascii=False) + '\n' for t in todos), encoding='utf-8')
        print(json.dumps({'systemMessage': f'm-workplace: chưa lưu được {len(todos)} TODO ({e}), sẽ thử lại ở lượt sau'}, ensure_ascii=False))
        return
    PENDING.unlink(missing_ok=True)
    append_jsonl(SENT, [{**t, 'at': now} for t in todos])
    skipped = len(todos) - n
    msg = f'đã thêm {n} TODO' + (f', {skipped} việc đã có sẵn' if skipped else '') if n else f'{skipped} TODO đã có sẵn, không thêm'
    print(json.dumps({'systemMessage': 'm-workplace: ' + msg}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(json.dumps({'systemMessage': f'm-workplace: hook save-todo lỗi: {e}'}, ensure_ascii=False))
    sys.exit(0)
