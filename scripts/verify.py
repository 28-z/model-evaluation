"""离线验证 v1 设计集、重建文档、复算匿名初测。"""
import csv
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples/banu"
BUILD = ROOT / "build"
SIZES = [20] * 6 + [50, 30]


def read(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def design():
    cases, scenarios = read("cases"), read("scenarios")
    ids = [f"{letter}{i:02}" for letter, n in zip("ABCDEFGH", SIZES) for i in range(1, n+1)]
    require([r["id"] for r in cases] == ids, "判分集编号或分组错误")
    require(list(Counter(r["group"] for r in cases).values()) == SIZES, "判分组数量异常")
    for c in cases:
        require(all(c[k].strip() for k in ("group","focus","user","context","checks","subject","red"))
                and re.search(r"O[1-6]", c["checks"]), c["id"] + " 缺字段或客观判法")
    require([r[0] for r in scenarios] == [f"{i:03}" for i in range(1, 201)], "话术编号异常")
    require(all(len(r) == 4 and all(r) for r in scenarios) and len({r[3] for r in scenarios}) == 200,
            "话术重复或字段不完整")
    require(list(Counter(r[1].split("／")[0] for r in scenarios).values()) == SIZES, "话术组数量异常")
    require([r[0] for r in read("plans")] == ["A","B","C","D","E","H1","H2"], "套餐或历史缺失")
    require([r[0] for r in read("rubric")] == [f"{i}分" for i in range(1, 6)]
            and all(len(r) == 4 and all(r) for r in read("rubric")), "评分档位不完整")
    subprocess.run([sys.executable, str(DATA / "render.py")], check=True)
    for name, expected in [("scenarios", [r[0] for r in scenarios]), ("cases", ids)]:
        xml = (BUILD / (name + ".xml")).read_text(encoding="utf-8")
        root = ET.fromstring("<root>" + xml + "</root>")
        rendered = [n.text for n in root.findall("table/tbody/tr/td[1]/p[1]") if n.text in expected]
        require(rendered == expected, name + " 导出题目不完整")
    # 供组装输入使用。共享测试资料另配，保留 ID 仅用于执行器关联。
    with (BUILD / "inputs.jsonl").open("w", encoding="utf-8") as out:
        for c in cases:
            out.write(json.dumps({k: c[k] for k in ("id", "context", "user")}, ensure_ascii=False)+"\n")
    print("两套设计题各 200 条，分组、编号、必填字段及文档导出通过。")
    return {row[0]: row[1].split("／")[0] for row in scenarios}


def pilot(groups):
    with (DATA / "pilot.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    require([r["题序"] for r in rows] == list(map(str, range(1, 21))), "题序异常")
    require(len({r["话术ID"] for r in rows}) == 20, "初测话术重复")
    scenes = [groups[r["话术ID"]] for r in rows]
    require(list(Counter(scenes).values()) == [4,3,3,4,3,3], "初测场景分布异常")
    output = []
    for i in range(1, 5):
        model = f"模型{i}"
        marks = [r[model+"_整题"] for r in rows]
        require(set(marks) <= {"对", "错"}, "非预期的整题判定")
        total = marks.count("对")
        stats = [model, total, len(rows), f"{total/len(rows):.0%}"]
        for dim in ("S1","S2","S3"):
            scores = [int(r[model+"_"+dim]) for r in rows]
            require(set(scores) <= set(range(1, 6)), "主观分越界")
            stats.extend([f"{mean(scores):.2f}", "/".join(str(scores.count(j)) for j in range(1,6))])
        print(*stats)
        output.append(stats + [sum(m == "对" and s == scene for m,s in zip(marks, scenes))
                               for scene in dict.fromkeys(scenes)])
    expected = [(6,"4.35","3.50","4.30"), (17,"4.95","4.60","4.60"),
                (12,"4.60","3.75","4.20"), (16,"4.55","4.30","4.50")]
    require([(r[1],r[4],r[6],r[8]) for r in output] == expected, "与初测报告不符，请核对版本")
    with (BUILD / "pilot-summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["模型", "整题对", "题数", "通过率", "S1均分", "S1各档", "S2均分",
                         "S2各档", "S3均分", "S3各档"] +
                        [f"{s}判对数(共{n}题)" for s,n in Counter(scenes).items()])
        writer.writerows(output)
    print("初测 20 题、80 条可见回答，整题判对数与 12 个主观均分均与报告一致。")


if __name__ == "__main__":
    pilot(design())
