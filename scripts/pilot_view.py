"""Generate the public pilot scorecard and review index from versioned, anonymous data."""
import argparse
import csv
import json
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'examples' / 'banu'
MODELS = (1, 2, 3, 4)


def load():
    scenarios = json.loads((DATA / 'scenarios.json').read_text(encoding='utf-8'))
    labels = {x[0]: x[1] for x in scenarios}
    with (DATA / 'pilot.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if [row['题序'] for row in rows] != [str(i) for i in range(1, 21)]:
        raise ValueError('请使用 v1 的 20 题初测记录')
    if len({r['话术ID'] for r in rows}) != len(rows):
        raise ValueError('话术 ID 重复')
    samples = []
    for r in rows:
        marks = tuple(r[f'模型{m}_整题'] for m in MODELS)
        if not set(marks) <= {'对', '错'}:
            raise ValueError(f"题号 {r['题序']} 有缺失或未知判定")
        sid = r['话术ID']
        samples.append((r['题序'], sid, labels[sid], marks))
    return samples


def scorecard(samples):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 314" width="1000" height="314" role="img" aria-labelledby="title">',
           '<title id="title">点餐助手初测 · 四组模型的逐题结果，文字版见下方逐题表</title>',
           '<rect width="1000" height="314" rx="20" fill="#111b2d"/>',
           '<g font-family="system-ui, PingFang SC, Microsoft YaHei, sans-serif" fill="#eef4ff">']

    def text(x, y, label, size=18, color='#eef4ff', align='start', weight=500):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{align}">{escape(str(label))}</text>')

    text(28, 42, '点餐助手  /  逐题判定', 24, weight=650)
    text(970, 40, '● 通过      × 未通过      每列为同一道题', 17, '#c2d1e6', 'end')
    text(28, 86, '题序', 16, '#b3c2db')
    text(862, 86, '判对', 16, '#b3c2db', 'middle')
    text(970, 86, '通过率', 16, '#b3c2db', 'end')
    for i, (number, _, _, marks) in enumerate(samples):
        x = 128 + 36 * i
        split = marks[1] != marks[3]
        if split:
            svg.append(f'<rect x="{x-16}" y="59" width="32" height="209" rx="9" fill="#283954"/>')
        text(x, 86, number, 17, '#ffffff' if split else '#b3c2db', 'middle')
        for j, mark in enumerate(marks):
            y = 119 + 43 * j
            if mark == '对':
                svg.append(f'<circle cx="{x}" cy="{y}" r="8" fill="#4fd6bd"/>')
            else:
                svg.append(f'<path d="M{x-6} {y-6}l12 12m0 -12l-12 12" stroke="#ff9c85" stroke-width="4" stroke-linecap="round"/>')
    for j, model in enumerate(MODELS):
        y = 126 + 43 * j
        passed = sum(marks[j] == '对' for *_, marks in samples)
        text(28, y, f'模型 {model}', 19)
        text(862, y, f'{passed}/{len(samples)}', 19, '#d9e6fa', 'middle')
        text(970, y, f'{passed/len(samples):.0%}', 23, align='end', weight=700)
    text(28, 295, '高亮列标记模型 2 与模型 4 判定不同的题目。', 16, '#c2d1e6')
    svg.append('</g></svg>')
    return '\n'.join(svg)+'\n'


def review(samples):
    lines = ['# 点餐助手初测逐题表', '',
             '按初测题序排列。话术 ID 对应[场景集](../examples/banu/scenarios.json)，不对应判分集的行号。场景名只用于定位话术，历史前文不完整。', '',
             '模型 2 和模型 4 的整题判定不同，或四组都答错时，最后一列会标记复核重点。这里沿用[历史原判](../examples/banu/pilot.csv)，不推断错误原因。', '',
             '| 题序 | 话术 ID | 场景与考点 | 模型 1 | 模型 2 | 模型 3 | 模型 4 | 复核重点 |',
             '|---:|---|---|:---:|:---:|:---:|:---:|---|']
    for number, sid, label, marks in samples:
        note = '四组均错' if '对' not in marks else ('2、4 分歧' if marks[1] != marks[3] else '')
        lines.append('| ' + ' | '.join([number, sid, label, *marks, note]) + ' |')
    lines.extend(['', '[查看复测清单](pilot.md) · [返回项目首页](../README.md)', ''])
    return '\n'.join(lines)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true', help='只核对已发布的图表和逐题表')
    args = cli.parse_args()
    data = load()
    for filename, render in [('pilot.svg', scorecard), ('questions.md', review)]:
        target = ROOT / 'docs' / filename
        result = render(data)
        if args.check:
            if not target.exists() or target.read_text(encoding='utf-8') != result:
                raise SystemExit(f'{filename} 与数据不一致，请运行 python3 scripts/pilot_view.py')
        else:
            target.write_text(result, encoding='utf-8')
        print(filename, 'OK')
