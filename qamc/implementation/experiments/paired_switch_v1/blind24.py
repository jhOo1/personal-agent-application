"""Prepare or verify two unfilled local forms from the frozen first batch only."""

import argparse
import json
import os
from pathlib import Path
import secrets
import sys

from score24 import ARMS, VERSION, read, validate_key

HERE = Path(__file__).resolve().parent
NAMES = ('reader-1.html', 'reader-2.html', 'key-private.json', '使用说明.txt')
START = '<script type="application/json" id="payload">'
GUIDE = """匿名建议评阅｜研究者说明

每位评阅者只使用分配给自己的一个 HTML 文件。请把两份表、进度文件和研究者的 key-private.json 分开保管。请勿转发整个目录。
使用本地浏览器打开。每份表分 24 组，每组 13 张。请独立判断每张卡片，无法判断可单独标记。
每组结束建议点击“导出进度”，妥善保留下载的 JSON。换浏览器或设备后可用同一份 HTML 导入自己的进度。
全部 312 张标记完毕后，再导出一次作为最终答卷。研究者需保留原始配对文件和两份最终答卷才能核对。
答卷包含匿名卡号、进度、评分和可选评语。不要在评语里填写姓名等个人信息。页面不会联网或自动提交。
"""


def restore(archive, directory):
    """Validate the complete first-batch linkage without returning model judgments."""
    import collect
    import repeat
    from collect import ev
    from leading_line import apply, recover
    from verify_inputs import Cache, canonical, normalized

    rows, manifest = collect.build(archive)
    assert len(rows) == 48 and manifest == read(HERE / 'MANIFEST.json')
    cache = Cache(directory)
    ratings = read(HERE / 'ratings.json')
    recovered = apply(ratings, read(HERE / 'first_lines.json'))
    indexed = read(HERE / 'advice_inputs.json')['questions']
    assert len(ratings) == len(indexed) == 24 and tuple(collect.NAMES) == ARMS
    cards, deliveries, sizes = {}, [], []
    for q, item in enumerate(ratings):
        sides = rows[2*q:2*q+2]
        plan = ev.task_plan(sides[0], cache)
        task = ev.public(sides[0])[0]
        assert plan and task == ev.public(sides[1])[0]
        drafts, wire_ids = {}, {}
        for side, row in enumerate(sides):
            packets = collect.packets(row, cache)[1]
            for arm in ARMS:
                packet = packets[arm]
                idx = indexed[q]['profiles'][side]['request'][arm]
                if packet is None:
                    assert arm == 'prior' and idx is None
                    drafts[side, arm] = None
                else:
                    args = normalized(ev.controlled(task, plan, packet))
                    assert wire_ids.setdefault(canonical(args), len(wire_ids)) == idx
                    drafts[side, arm] = cache.read(args)['answer']
                    assert drafts[side, arm]
        texts = sorted({t for t in drafts.values() if t}, key=ev.digest)
        assert len(wire_ids) == len(texts) == len(item['scores'])
        pairs = [p['delivery'] for p in item['profiles']]
        deliveries.append(pairs)
        sizes.append(len(texts))
        for side, row in enumerate(sides):
            for arm, idx in pairs[side].items():
                assert drafts[side, arm] == (texts[idx] if idx is not None else None)
            for t, text in enumerate(texts):
                for j, grader in enumerate(collect.JUDGES):
                    args = repeat.arguments(row, text, grader)
                    reply = cache.read(args).get('answer')
                    assert collect.parse(reply) == item['scores'][t][j][side]
                    assert recover(reply) == recovered[q]['scores'][t][j][side]
                cards[q, t, side] = dict(question=row['question'], history=row['history'], answer=text)
    assert len(cards) == len({ev.digest(c) for c in cards.values()}) == 312
    return cards, sizes, deliveries


def order(sizes, rng):
    """Balance questions across 24 blocks. Separate the two views of each answer."""
    blocks = [{} for _ in range(24)]
    for start in (0, 12):
        for q in rng.sample(range(24), 24):
            choices = rng.sample(range(start, start + 12), 12)
            for j in sorted(choices, key=lambda x: len(blocks[x]))[:sizes[q]]:
                blocks[j][q] = None
    assert all(len(b) == 13 for b in blocks)
    for q, n in enumerate(sizes):
        first = [k for k in range(12) if q in blocks[k]]
        second = [k for k in range(12, 24) if q in blocks[k]]
        for i, t in zip(reversed(first), rng.sample(range(n), n), strict=True):
            j = rng.choice([b for b in second if b - i >= 4])
            second.remove(j)
            side = rng.randrange(2)
            blocks[i][q] = (q, t, side)
            blocks[j][q] = (q, t, 1-side)
    result = []
    for block in blocks:
        pending = list(block)
        while pending:
            recent = {q for q, _, _ in result[-4:]}
            q = rng.choice([v for v in pending if v not in recent])
            result.append(block[q])
            pending.remove(q)
    return result


def pack(cards, sizes, deliveries):
    rng = secrets.SystemRandom()
    key = dict(version=VERSION, sizes=sizes, deliveries=deliveries, forms=[])
    forms = []
    for _ in range(2):
        form = secrets.token_hex(16)
        mapping, deck = {}, []
        for link in order(sizes, rng):
            opaque = secrets.token_hex(16)
            mapping[opaque] = list(link)
            deck.append(dict(id=opaque, **cards[link]))
        key['forms'].append({'form': form, 'map': mapping})
        forms.append(dict(version=VERSION, form=form, cards=deck))
    validate_key(key)
    return key, forms


def render(payload):
    data = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = (HERE / 'reader24.html').read_text(encoding='utf8')
    assert template.count('%%CARDS%%') == 1
    return template.replace('%%CARDS%%', data)


def verify(key, docs, cards, sizes, deliveries):
    validate_key(key)
    assert key['sizes'] == sizes and key['deliveries'] == deliveries
    orders = []
    for doc, form in zip(docs, key['forms'], strict=True):
        payload = json.loads(doc.split(START, 1)[1].split('</script>', 1)[0])
        ids = list(form['map'])
        expected = [dict(id=k, **cards[tuple(form['map'][k])]) for k in ids]
        assert payload == dict(version=VERSION, form=form['form'], cards=expected)
        assert render(payload) == doc
        links = list(form['map'].values())
        assert all(len({r[0] for r in links[i:i+13]}) == 13 for i in range(0, 312, 13))
        first = {}
        for i, (q, t, side) in enumerate(links):
            assert q not in {r[0] for r in links[max(0, i-4):i]}
            if (q, t) in first:
                assert i // 13 - first[q, t] >= 4
            first[q, t] = i // 13
        orders.append(links)
    assert orders[0] != orders[1]


def main(mode, archive, directory, out):
    from verify_inputs import _guard

    out = out.resolve()
    if out.is_relative_to(HERE.parents[3]) or out.is_relative_to(directory.resolve()):
        raise ValueError('Select a separate local directory')
    if mode == 'prepare' and out.exists() and any(out.iterdir()):
        raise FileExistsError('Output already contains files')
    allowed = {str(out / name) for name in NAMES}

    def guard(event, args):
        if mode == 'prepare':
            if event == 'os.mkdir' and args[0] == str(out):
                return
            if event == 'open' and args[0] in allowed and args[2] & os.O_EXCL:
                return
        _guard(event, args)

    sys.addaudithook(guard)
    for var in ('TEMP', 'TMP', 'TMPDIR'):
        if var in os.environ:
            local = Path(os.environ[var]) / 'data-gym-cache'
            if local.is_dir():
                os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(local))
    src = restore(archive, directory)
    if mode == 'prepare':
        key, payloads = pack(*src)
        docs = [render(payload) for payload in payloads]
        verify(key, docs, *src)
        out.mkdir(exist_ok=True)
        files = [*docs, json.dumps(key, separators=(',', ':')), GUIDE]
        for name, content in zip(NAMES, files, strict=True):
            with (out / name).open('x', encoding='utf8', newline='\n') as f:
                f.write(content)
    saved = read(out / NAMES[2])
    html = [(out / name).read_text(encoding='utf8') for name in NAMES[:2]]
    verify(saved, html, *src)
    print('Verified 2 blank local forms, 312 cards per form, 624 archived model cells.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('prepare', 'verify'))
    for arg in ('archive', 'directory', 'out'):
        cli.add_argument(arg, type=Path)
    sys.dont_write_bytecode = True
    try:
        main(**vars(cli.parse_args()))
    except FileExistsError:
        raise SystemExit('Existing files were preserved. Use verify to check an existing pack.') from None
    except Exception as exc:
        import traceback
        lines = [str(n) for frame, n in traceback.walk_tb(exc.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline form check failed ({type(exc).__name__}, lines {",".join(lines)})') from None
