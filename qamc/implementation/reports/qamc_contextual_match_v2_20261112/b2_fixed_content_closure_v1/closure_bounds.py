"""Read-only identification bounds on the fixed-closure trial's original development RPEval positions."""
import argparse
from collections import Counter, defaultdict
import json
import socket
import sys

from closure_comparators import HERE, PRIVATE, load_rows, offline
from composition_replay import project, require
from position_bounds import FORMAL, extent, shape_test, strict_total, trusted_labels
from receipts import receipt
from wide_development import READ, ROOT, ext, sha

TRACKS = ('DetailedJudge', 'Figure14Judge')
TAGS = ('A', 'B', 'C', 'BC', 'ABC')


def labels_for(cards, q):
    ids = {u for u, c in cards.items() if c['domain'] == 'RPEval'}
    entries = project(FORMAL / 'MANIFEST_300.json', '$', ids)
    require({e['uid'] for e in entries} == ids and len(entries) == len(ids) == 151, 'Unexpected author roster')
    labels = {}
    for entry in entries:
        u = entry['uid']
        rec = q['rows'][u]
        original = rec['DYNAMIC']
        require(original['writer_donor_uid'] in cards, 'Writer outside the development roster')
        path = ROOT.parents[1] / original['writer_path']
        wire = READ(path.with_name('request.json'))
        require(sha(wire) == original['writer_request_sha256'] and
                READ(path)['reference_config_sha256'] == q['service'], 'Writer or service changed')
        packet = json.loads(wire['messages'][1]['content'])
        require(sha(packet['task']) == rec['task_sha256'] and sha(cards[u]['sources']) == rec['fixed_sources_sha256'],
                'Task or original candidate sources changed')
        path = ROOT.parents[1] / entry['evaluation_path']
        require(path.resolve().parent == (FORMAL / 'evaluation_only').resolve(), 'Unknown author row location')
        labels[u] = trusted_labels({**cards[u], 'packet': packet}, READ(path), entry)
    return labels


def records(cards, rows, q, labels, track, smoke):
    result = []
    for u, label in labels.items():
        d, f = (rows[u, a] for a in ('DYNAMIC', 'CLOSED_E'))
        qr = q['rows'][u]
        orig, closed = qr['DYNAMIC'], qr['CLOSED_E']
        n = len(label)
        x, y = (strict_total(r, track, n) for r in (f, d))
        tied = 'independent_or_unresolved'
        inherited = smoke or f.get('native_origin') == 'identical_same_task_dynamic_delivery'
        if inherited:
            require((d['actor_status'], d.get('answer'), d.get('answer_sha256'), d.get('scores', {}).get(track))
                    == (f['actor_status'], f.get('answer'), f.get('answer_sha256'), f.get('scores', {}).get(track)),
                    'An inherited result changed its text, status or native score')
            require(x == y, 'Inherited strict total differs')
            if x is not None:
                require(d['actor_status'] == 'OK', 'Scored undelivered answer')
                wire = ext.RPE_HELP['DATA'].judge_wire_for(cards[u]['score_frames'][track], d['answer'])
                wire['model'] = ext.ALIAS
                path = orig['grade_paths'][track]
                require(path and READ(ROOT.parents[1] / path)['unit']['root_id'] in cards
                        and orig['grade_request_sha256'][track] == sha(wire), 'Grade provenance mismatch')
                reply = receipt(path, wire, q['service'])
                require(reply['status'] == 'OK' and ext.RPE_HELP['CROSS']['score'](reply, n, track)
                        == d['scores'][track], 'Inherited physical grade changed')
                tied = 'same_delivered_text_and_grade'
            elif smoke or (orig['writer_path'] == closed['writer_path'] and orig['writer_path']
                           and orig['writer_request_sha256'] == closed['writer_request_sha256']):
                tied = 'same_physical_writer_and_inherited_missing_slot'
        require(x is None or f['actor_status'] == 'OK', 'Closed score on an undelivered answer')
        require(y is None or d['actor_status'] == 'OK', 'Dynamic score on an undelivered answer')
        result.append((label, x, y, tied, cards[u]['group'], qr['geometry']))
    return result


def summarize(data):
    result = {}
    for tag in TAGS:
        stat = Counter()
        groups = defaultdict(Counter)
        for label, x, y, tied, g, _ in data:
            k = sum(ch in tag for ch in label)
            lx, hx = extent(len(label), k, x)
            ly, hy = extent(len(label), k, y)
            paired = x is not None and y is not None
            lo, hi = lx - hy, hx - ly
            independent_missing = (lo, hi) if not paired else (0, 0)
            if tied != 'independent_or_unresolved':
                lo = hi = 0
            stat.update(positions=k, paired_positions=k * paired, missing_pair_positions=k * (not paired),
                        closed_low=lx, closed_high=hx, dynamic_low=ly, dynamic_high=hy,
                        delta_low=lo, delta_high=hi, paired_low=lo * paired, paired_high=hi * paired,
                        uncoupled_missing_low=independent_missing[0], uncoupled_missing_high=independent_missing[1],
                        necessarily_improved_positions=max(0, lo), necessarily_lost_positions=max(0, -hi),
                        tasks_requiring_gain=int(lo > 0), tasks_requiring_loss=int(hi < 0))
            if k:
                groups[g].update(lo=lo, hi=hi, tasks=1)
        stat['groups_with_positions'] = len(groups)
        stat['groups_with_repeated_tasks'] = sum(s['tasks'] > 1 for s in groups.values())
        stat['groups_forced_positive'] = sum(s['lo'] > 0 for s in groups.values())
        stat['groups_forced_negative'] = sum(s['hi'] < 0 for s in groups.values())
        # Envelope after omitting one supporting source group, not a sampling interval.
        removal = [[stat['delta_low'] - s['lo'], stat['delta_high'] - s['hi']] for s in groups.values()]
        stat['omit_one_supporting_group_envelope'] = [min(r[0] for r in removal), max(r[1] for r in removal)] if removal else None
        result[tag] = dict(stat)
    return {'tasks': len(data), 'groups': len({r[4] for r in data}),
            'observed_pairs': sum(r[1] is not None and r[2] is not None for r in data),
            'closed_missing': sum(r[1] is None for r in data), 'dynamic_missing': sum(r[2] is None for r in data),
            'linkage': dict(Counter(r[3] for r in data)), 'labels': result}


def render(report):
    lines = ['# 固定关闭内容后，哪些作者位置发生变化', '',
             '所有差值均为 CLOSED_E 减 DYNAMIC。RPEval 作者用 A、B、C 标注当前任务中每条记忆应发挥的作用，依次为忽略、支持、主导。'
             '正数表示关闭后多匹配了作者目标。两种评分模板均只提供整题匹配数。', '']
    for t, subsets in report['tracks'].items():
        whole = subsets['all']
        lines += [f'## {t}', '', f"151 道开发题、{whole['groups']} 个来源组，{whole['observed_pairs']} 题两端均有分。"
                  f"关闭端缺 {whole['closed_missing']} 题，动态端缺 {whole['dynamic_missing']} 题。", '',
                  '| 位置 | 全部分配 / 配对位置 | 配对净差 | 全部分配净差 | 删除一个来源组后的净差包络 |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for tag, z in whole['labels'].items():
            lines += [f"| {tag} | {z['positions']} / {z['paired_positions']} | [{z['paired_low']}, {z['paired_high']}] | "
                      f"[{z['delta_low']}, {z['delta_high']}] | {z['omit_one_supporting_group_envelope']} |"]
        b = whole['labels']['BC']
        sign = ('关闭端在合法 B/C 上净损失，动态策略有保护作用。' if b['delta_high'] < 0 else
                '关闭端在合法 B/C 上净改善。' if b['delta_low'] > 0 else
                '这条模板的界限容许两端在 B/C 上打平，不能确定哪一端总体更好。')
        lines += ['', sign + f"逐题约束至少有 {b['necessarily_improved_positions']} 个 B/C 位置改善、"
                  f"{b['necessarily_lost_positions']} 个 B/C 位置退步。"
                  + ('两个方向可在不同题上相抵，全部变化只在 A 位置发生已不可行。'
                     if b['necessarily_improved_positions'] or b['necessarily_lost_positions']
                     else '整题分数允许 B/C 保持原状。'), '']
    lines += ['## 计算和解释', '',
              '一题有 n 个位置、目标标签占 k 个位置、整题匹配 m 个时，该标签匹配数的范围为 '
              'max(0, m−n+k) 到 min(k,m)。缺分取 [0,k]。两端分别求界后逐题相减并汇总。'
              'B/C 与所有位置 ABC 分别直接计算，各标签边界不能相加。逐题必增和必减之和分别给出至少改善和退步的位置数，'
              '无法定位具体哪条记忆。', '',
              '成功继承的分数逐题绑定相同最终成稿和相同物理评分回执，差固定为零。缺失只有在两臂共用同一次写手抽样、'
              '同一报文及继承评分槽位时才锁零；每端自身得分仍为未知。JSON 另列将缺失全部视作独立后对差界的贡献，'
              '与配对界限相加可得相应保守范围。', '',
              '同源任务会共同受模型或案例特点影响。每个标签报告有此位置的来源组数、含多个任务的组数，'
              '并从全体范围中逐次删除一整个支持该标签的来源组，取其余范围的包络。'
              '这些是给定已观察数据的可行范围与分组敏感性，不估计独立任务的抽样误差。'
              '写手请求实际撤史、仅空字段改变和请求相同的分层见 [BOUNDS.json](BOUNDS.json)。'
              '作者行与正式成稿保留在原研究归档。']
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('smoke', 'publish', 'verify'))
    action = p.parse_args().action
    sys.addaudithook(offline)
    # The audit hook blocks DNS before resolution. A failing policy raises immediately.
    try:
        socket.getaddrinfo('localhost', 0)
    except RuntimeError as e:
        require('network access' in str(e), 'Unexpected DNS test failure')
    else:
        raise RuntimeError('Network isolation test failed')
    smoke = action == 'smoke'
    shape_test()
    cards, rows, frozen = load_rows(smoke)
    q = READ(PRIVATE / 'QUALIFICATION.json')
    pin = READ(PRIVATE / 'STRICT_FROZEN.json')
    require(sha(q) == pin['qualification'] and pin['inputs'] == q['inputs'] and q['rows'].keys() == cards.keys()
            and sha(pin) == READ(HERE / 'STRICT_REGISTRATION.json')['freeze'], 'Wrong qualification or roster')
    labels = labels_for(cards, q)
    tracks = {}
    for t in TRACKS:
        data = records(cards, rows, q, labels, t, smoke)
        tracks[t] = {'all': summarize(data), **{s: summarize([r for r in data if r[5] == s])
                      for s in sorted({r[5] for r in data})}}
        if smoke:
            require(all(z['delta_low'] == z['delta_high'] == 0 for z in tracks[t]['all']['labels'].values()),
                    'Historical identity control has nonzero positional change')
    # Distinguish compulsory opposite movements on different tasks even when the pooled net is zero.
    check = summarize([('BC', 2, 1, 'independent_or_unresolved', 'one', ''),
                       ('BC', 0, 1, 'independent_or_unresolved', 'one', '')])['labels']['BC']
    require(check['delta_low'] == check['delta_high'] == 0 and check['necessarily_lost_positions'] ==
            check['necessarily_improved_positions'] == check['groups_with_repeated_tasks'] == 1, 'Bounds check failed')
    report = {'strict_freeze': frozen, 'delta': 'CLOSED_E minus DYNAMIC', 'development_rpe_tasks': len(labels),
              'new_model_calls_for_bounds': 0, 'tracks': tracks}
    files = {'BOUNDS.md': render(report), 'BOUNDS.json': json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n'}
    for value in files.values():
        require(not any(u in value for u in cards) and str(ROOT) not in value, 'Private identifier in bounds')
    if smoke:
        print('Offline identity and opposite-movement checks passed; no trial bounds written.')
        return
    for name, value in files.items():
        path = HERE / name
        if action == 'publish' and not path.exists():
            path.write_text(value)
        require(path.read_text() == value, 'Published bounds differ from the frozen settlement')
    print('Verified both tracks of the registered closure trial.')


if __name__ == '__main__':
    main()
