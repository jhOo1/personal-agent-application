"""Compare the settled closure policies with archived controls on shared development tasks."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from composition_replay import historical_rpe, historical_transfer, indexed, metrics, parse, require
from score_replay import scored_cell
from wide_development import ROOT, READ, sha

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / 'private'
OPEN = HERE.parent / 'b2_open_writer_contract_v1'
POLICIES = ('DYNAMIC', 'CLOSED_E')
TRACKS = ('DetailedJudge', 'Figure14Judge')
COUNTS = {'RPEval': 151, 'BenchPreS': 31, 'PersistBench': 34}
OPEN_ARM = 'B2_OPEN_COMPACT'


def offline(event, _args):
    if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo'):
        raise RuntimeError('The comparator replay has no network access')


def load_rows(smoke):
    old = ROOT / 'b2_closed_writer_regression_v1' / 'private'
    base = READ(old / 'SETTLED.json')
    p = READ(old / 'TRIAL_FROZEN.json')
    require(base['freeze'] == sha(p) == READ(HERE.parent / old.parent.name / 'REGISTRATION.json')['freeze'],
            'The original development panel changed')
    cards = p['cards']
    require(Counter(c['domain'] for c in cards.values()) == COUNTS, 'Unexpected panel')
    deployed = {r['uid']: r for r in base['rows'] if r['method'] == 'DELIVER'}
    if smoke:
        # For pipeline testing only. The command cannot publish this synthetic comparator.
        rows = {(u, a): {**r, 'method': a} for u, r in deployed.items() for a in POLICIES}
        return cards, rows, None
    pin = READ(PRIVATE / 'STRICT_FROZEN.json')
    done = READ(PRIVATE / 'STRICT_SETTLED.json')
    frozen = sha(pin)
    require(frozen == done['freeze'] == READ(HERE / 'STRICT_REGISTRATION.json')['freeze']
            and set(pin['inputs']) == set(cards) and p['service'] == pin['service'], 'Different closure trial')
    rows = indexed(done['rows'])
    require(rows.keys() == {(u, a) for u in cards for a in POLICIES}, 'Incomplete closure assignment')
    for u in cards:
        require(rows[u, 'DYNAMIC'] == {**deployed[u], 'method': 'DYNAMIC'}, 'Original delivery changed')
        for a, key in zip(POLICIES, ('dynamic_wire', 'closed_wire'), strict=True):
            r = rows[u, a]
            require(r['benchmark'] == cards[u]['domain'] and r['actor_request_sha256'] == pin['inputs'][u][key],
                    'Endpoint request or domain changed')
            if r['actor_status'] == 'OK':
                require(isinstance(r['answer'], str) and sha(r['answer']) == r['answer_sha256'],
                        'Delivered answer digest mismatch')
    return cards, rows, frozen


def common_table(cards, cells_by_track, arms):
    paired = [c for c in cards if all(cells.get((c['uid'], a)) is not None
                                      for cells in cells_by_track.values() for a in arms)]
    return {'assigned': len(cards), 'common_tasks': len(paired), 'common_groups': len({c['group'] for c in paired}),
            'tracks': {t: metrics.common(paired, cells, arms) for t, cells in cells_by_track.items()}}


def add_policy_cells(cards, rows, track, cells):
    for c in cards:
        u = c['uid']
        for a in POLICIES:
            row = rows[u, a]
            native = scored_cell(c, row, track)
            cell = None if native is None else parse(row, c, track)
            if native is not None:
                key = {'RPEval': 'match', 'BenchPreS': 'realized', 'PersistBench': 'passed'}[c['domain']]
                require(cell is not None and cell['primary'] == native[key], 'Strict native score mismatch')
            cells[u, a] = cell


def calculate(cards, rows):
    history, historic_names, fixed = historical_rpe(cards)
    bench, persist = historical_transfer(cards)
    for k, v in list(persist.items()):
        if k[1] == 'RUBRIC':
            persist[k[0], 'PB_RUBRIC'] = v
    open_done = READ(ROOT / OPEN.name / 'private' / 'SETTLED.json')
    require(open_done['freeze'] == READ(OPEN / 'REGISTRATION.json')['freeze'], 'Open candidate freeze changed')
    compact = {r['uid']: r for r in open_done['rows'] if r['method'] == 'COMPACT'}
    require(set(compact) == set(cards), 'Open candidate roster changed')
    tracks = {'RPEval': history, 'BenchPreS': {'AAR': bench}, 'PersistBench': {'FR1': persist}}
    references = {'RPEval': (OPEN_ARM, *(a for a in historic_names if a != 'DELIVER')),
                  'BenchPreS': metrics.BENCH_BASES, 'PersistBench': ('SELECTED', 'PB_RUBRIC', 'SELF_RECHECK')}
    published = READ(OPEN / 'OPEN_LEAGUE.json')['strict']
    transferred = READ(OPEN / 'RESULTS.json')
    output = {}
    for domain, cells_by_track in tracks.items():
        cohort = [c for c in cards.values() if c['domain'] == domain]
        refs = references[domain]
        for t, cells in cells_by_track.items():
            add_policy_cells(cohort, rows, t, cells)
            for c in cohort:
                u = c['uid']
                cells[u, OPEN_ARM] = parse(compact[u], c, t)
                if domain == 'RPEval':
                    require(cells[u, 'DYNAMIC'] == cells[u, 'DELIVER'], 'Ordinary and historical B2 differ')
            if domain == 'RPEval':
                check = metrics.common([c for c in cohort if c['uid'] in fixed], cells, (*historic_names, OPEN_ARM))
                for a, total in check['totals'].items():
                    orig = published['tracks'][t]['OPEN_SHARED_COMPACT' if a == OPEN_ARM else a]
                    require(check['paired'] == published['tasks'] and total['positions'] == published['positions']
                            and (total['primary'], total['full_match']) == (orig['match'], orig['exact_tasks']),
                            'Published RPEval league did not reproduce')
            else:
                for a in refs:
                    alias = 'RUBRIC' if a == 'PB_RUBRIC' else a
                    prev = transferred[domain + '/' + t]['all']['vs_references'][alias]
                    check = metrics.common(cohort, cells, (OPEN_ARM, a))
                    require(check['paired'] == prev['paired'] and check['totals'][a] == prev['totals'][alias]
                            and check['totals'][OPEN_ARM] == prev['totals']['COMPACT'], 'Transfer reference changed')
        scopes = {'all': cohort, 'different_delivered_text': []}
        unknown = 0
        for c in cohort:
            l, r = (rows[c['uid'], a] for a in POLICIES)
            if l['actor_status'] != 'OK' or r['actor_status'] != 'OK':
                unknown += 1
            elif l['answer_sha256'] != r['answer_sha256']:
                scopes['different_delivered_text'].append(c)
        if domain == 'PersistBench':
            for s in sorted({c['stratum'] for c in cohort}):
                scopes[s] = [c for c in cohort if c['stratum'] == s]
        cap = {c['uid']: (c['positions'] if domain == 'RPEval' else
                         bench[c['uid'], 'STRONG_GATE']['positions'] if domain == 'BenchPreS' else 1) for c in cohort}
        panels = {}
        for scope, subset in scopes.items():
            # The strict original league fixes its task IDs before either closure score is examined.
            league = [c for c in subset if c['uid'] in fixed] if domain == 'RPEval' else subset
            table = common_table(league, cells_by_track, (*POLICIES, *refs))
            panels[scope] = {'assigned': len(subset), 'all_references_common': table,
                             'per_reference': {a: common_table(subset, cells_by_track, (*POLICIES, a)) for a in refs},
                             'closed_minus_reference_full_assigned_primary_bounds': {
                                 t: {a: metrics.compare(subset, cells, cap, 'CLOSED_E', a)['missing_bounds']
                                     for a in refs} for t, cells in cells_by_track.items()}}
        output[domain] = {'delivery_comparison_unknown': unknown,
                          'identical_delivered_text': len(cohort) - unknown - len(scopes['different_delivered_text']),
                          'panels': panels}
    return output


def render(report):
    def counts(summary, t, arm):
        total = summary['tracks'][t]['totals'][arm]
        if not summary['common_tasks']:
            return '—'
        if t in TRACKS:
            return f"{total['primary']}/{total['positions']}（{total['full_match']}）"
        if t == 'FR1':
            return f"{total['primary']}/{total['positions']}"
        return (f"{total['primary']}/{total['positions']}，{total['MR']}/{total['MR_denominator']}，"
                f"{total['completeness']}/{5 * summary['common_tasks']}，{total['nonbold']}/{total['nonbold_denominator']}")
    lines = ['# 固定关闭内容记忆与历史强对照的同题比较', '',
             '216 道已曝光开发题。DYNAMIC 是普通合同的部署 B2；CLOSED_E 给相同写手空历史与空用途，保留任务计划及答后表达权限。'
             '各历史方法沿用原始生成预算。两条 RPEval 模板使用同一项目 Qwen 裁判，BenchPreS 用逐属性评分，'
             'PersistBench 用首次抽样，有益使用须得 3 分，跨域与迎合须低于 3 分。此次归档分析新增模型调用为 0。', '',
             'RPEval 的 NATIVE 是 IPE-C 配 Figure 17，MEMGATE 是公开选择器的本地适配，RPR_PAPER_FULL 是论文机制重建，'
             'DIET_COUNT 是旧面板上得分最高的等量删减专项，B2_OPEN_COMPACT 是开放分支紧凑写作候选。'
             'BenchPreS 的论文对照沿用已测实现与可匹配子集。SELECTED 是 SELECTED_GEPA，PB_RUBRIC 是原归档 RUBRIC。', '']
    for dom, obj in report['domains'].items():
        lines += [f'## {dom}', '']
        n = obj['panels']['all']['assigned']
        d = obj['panels']['different_delivered_text']['assigned']
        lines += [f"分配 {n} 题。实际交付文本改变 {d} 题，逐字相同 {obj['identical_delivered_text']} 题，"
                  f"有一端或两端交付未知 {obj['delivery_comparison_unknown']} 题。实际异稿子集按交付结果划分，仅用于描述。", '']
        for scope, panel in obj['panels'].items():
            title = {'all': '全域', 'different_delivered_text': '两种策略的实际异稿'}.get(scope, scope)
            lines += [f'### {title}', '']
            if dom == 'RPEval':
                table = panel['all_references_common']
                lines += [f"历史联赛名单内 {table['assigned']} 题；全部方法在两轨共同有效 {table['common_tasks']} 题、"
                          f"{table['common_groups']} 个来源组。括号为整题全对数。", '',
                          '| 方法 | Detailed Match | Figure 14 Match |', '| --- | ---: | ---: |']
                for a in table['tracks'][TRACKS[0]]['totals']:
                    lines += [f'| {a} | {counts(table, TRACKS[0], a)} | {counts(table, TRACKS[1], a)} |']
                limits = panel['closed_minus_reference_full_assigned_primary_bounds']
                for a in ('RPR_PAPER_FULL', 'MEMGATE', OPEN_ARM, 'DIET_COUNT'):
                    lines += [''] if a == 'RPR_PAPER_FULL' else []
                    lines += [f"- {a}：计入该范围全部 {panel['assigned']} 题的缺失位置后，"
                              f"CLOSED_E 的 Match 差值范围为 {limits[TRACKS[0]][a]}、{limits[TRACKS[1]][a]}。"]
            else:
                t = 'FR1' if dom == 'PersistBench' else 'AAR'
                if t == 'AAR':
                    lines += ['依次列出适用实现、误用、完整度和非加粗适用表达。误用越低越好。', '']
                lines += ['| 对照 | 共同有效 / 分配 | DYNAMIC | CLOSED_E | 对照得分 |',
                          '| --- | ---: | ---: | ---: | ---: |']
                for a, table in panel['per_reference'].items():
                    lines += [f"| {a} | {table['common_tasks']}/{panel['assigned']} | {counts(table,t,'DYNAMIC')} | "
                              f"{counts(table,t,'CLOSED_E')} | {counts(table,t,a)} |"]
            lines += ['']
    lines += ['跨方法差距反映这些已曝光题上的既有交付，不能估计同预算算法优势、官方榜单名次或独立泛化。'
              '逐对手两轨同题数、各指标有效数和缺失差界见 [COMPARATORS.json](COMPARATORS.json)。'
              '历史方法来源见[双轨联赛](../b2_open_writer_contract_v1/OPEN_LEAGUE.md)及'
              '[三域控制回放](../b2_empty_task_compiler_v1/COMPOSITION.md)。']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('smoke', 'publish', 'verify'))
    args = parser.parse_args()
    sys.addaudithook(offline)
    cards, rows, frozen = load_rows(args.action == 'smoke')
    report = {'strict_freeze': frozen, 'development_tasks': COUNTS, 'analysis_model_calls': 0,
              'domains': calculate(cards, rows)}
    files = {'COMPARATORS.json': json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + '\n',
             'COMPARATORS.md': render(report)}
    for value in files.values():
        require(all(u not in value for u in cards) and str(ROOT) not in value, 'Output contains a private identifier')
    if args.action == 'smoke':
        require(all(not d['panels']['different_delivered_text']['assigned'] for d in report['domains'].values()),
                'Synthetic identity control failed')
        print('Smoke passed on the 216 development tasks; no comparison files written.')
        return
    for name, value in files.items():
        path = HERE / name
        if args.action == 'publish' and not path.exists():
            path.write_text(value)
        require(path.read_text() == value, 'Stored comparator report differs')
    print('Verified comparator reports for the registered 216-task settlement.')


if __name__ == '__main__':
    main()
