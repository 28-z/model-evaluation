"""从飞书多维表格 JSON 读取历史样本，仅输出匿名评分矩阵。"""
import csv
import json
import sys
from pathlib import Path


def extract(data):
    if data["has_more"] or len(data["data"]) != 23:
        raise ValueError("初测表行数或分页发生变化，需核对版本")
    fields = data["fields"]

    def column(name):
        index, = [i for i, field in enumerate(fields) if field.startswith(name)]
        return index

    models = [f"模型{i}" for i in range(1, 5)]
    required = [column(name) for name in ["用户话术"] + [m+"输出" for m in models]]
    columns = [[column(m+"·"+kind) for kind in
                ("客观评定", "主观评定维度", "评定维度二", "评定维度三")] for m in models]
    path = Path(__file__).resolve().parents[1] / "examples/banu/scenarios.json"
    scenarios = {r[3]: r[0] for r in json.loads(path.read_text(encoding="utf-8"))}

    def scalar(v):
        return v[0] if isinstance(v, list) and len(v) == 1 else v

    rows = []
    for row in data["data"]:
        if not any(row[i] for i in required):
            if any(v and scalar(v) != "----" for v in row):
                raise ValueError("出现新的未完成记录，请人工核实")
            continue
        if not all(row[i] for i in required):
            raise ValueError("话术或回答不完整")
        values = []
        for indices in columns:
            mark, *scores = [str(scalar(row[i])) for i in indices]
            if mark not in ("对", "错") or not all(s in ("1","2","3","4","5") for s in scores):
                raise ValueError(f"第 {len(rows)+1} 条评分格式变化，请核实")
            values.extend([mark, *scores])
        rows.append([len(rows)+1, scenarios[row[required[0]].strip()], *values])
    if len(rows) != 20:
        raise ValueError("历史样本数变化，请核对后另存新版本")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["题序", "话术ID"] + [m+"_"+k for m in models for k in ("整题","S1","S2","S3")])
    writer.writerows(rows)


if __name__ == "__main__":
    extract(json.load(sys.stdin)["data"])
