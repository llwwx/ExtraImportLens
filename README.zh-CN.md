<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ExtraImportLens · 单装 html 缺少 tabulate，同时选择 html 和 tables 可覆盖两项导入" width="100%">

**逐个核查 Python 可选依赖组合，发现仅在完整安装时被掩盖的依赖缺失。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ExtraImportLens/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

开发者可能安装了所有可选组件，而用户只选渲染器。对外说明支持哪些组合前，可按这些组合逐一核对同一模块。

## 一分钟上手 · 完整安装会掩盖单个可选项的问题

[report.py](examples/report.py) 导入 Jinja2 和 tabulate。在 `"extras":["tables","html"]` 下通过，但只安装 `html` 的用户会缺少 tabulate。可把同一文件放入两套安装组合分别检查。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python extraimportlens.py examples/combined_extras.json --json
```

[完整输入](examples/combined_extras.json) · [完整报告](examples/combined_extras.report.json) · 退出码 `1` · `details.violations`

```json
[
  {
    "file": "report.py",
    "line": 4,
    "module": "tabulate",
    "extra": "html",
    "reason": "undeclared_dependency"
  }
]
```

每项功能在 `extra`（单个名称或表示基础安装的 null）与 `extras`（非空列表）之间二选一。名称须与[可选依赖声明](examples/profiles.toml) 一致，列表顺序无关。每次只计基础依赖和当前选中的可选项。工具解析源码与声明，不安装依赖，也不求值环境标记。

<img src="assets/demo.zh-CN.svg" alt="combined_extras.json 的终端结果及退出码 1" width="100%">

## 为什么用 ExtraImportLens

- 可选功能引用了未声明的包。
- 导入名与发行名不同。
- 基础安装依赖额外组件。

<img src="assets/concept.zh-CN.svg" alt="单装 html 缺少 tabulate，同时选择 html 和 tables 可覆盖两项导入" width="100%">

`html` 声明了 Jinja2，`tables` 声明了 tabulate。只有**第二种组合**没有声明 `report.py` 第 4 行所需的依赖。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python extraimportlens.py examples/clean.json
python -m pip install .
extraimportlens examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
extraimportlens examples/flagged.json
```

## 工作原理

解析 Python 语法树，不导入待查文件。把绝对导入的根模块映射到发行包，将规范化后的包名与选定依赖集合比较。未映射的模块和缺少的依赖声明都附带文件名与行号。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from extraimportlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["pyproject"] = "without.toml"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "feature_files": 1,
  "checked_imports": 1,
  "violations": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
extraimportlens examples/clean.json --json > report.json
```

## 输入与输出

`pyproject` 指向静态声明依赖的 TOML 文件。`features` 每项都需有非空 `files` 列表，以及 `extra` 或 `extras` 二者之一。配置和源码都用输入目录下的相对路径、UTF-8 编码，每个文件最多 2,000,000 字节。用 `import_map` 映射根模块，用 `local_modules` 列出本地模块。标准库名称来自 `sys.stdlib_module_names`。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `pyproject` | `with.toml` | `without.toml` |
| `features` | 数组 (1) | 数组 (1) |
| `import_map` | 对象 (1) | 对象 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `feature_files` | `1` | `1` |
| `checked_imports` | `1` | `1` |
| `violations` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
extraimportlens [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

条件导入和 `TYPE_CHECKING` 下的导入都会计入。动态依赖声明会被拒绝。检查不推断动态导入或传递依赖。依赖项只解析发行包名，不计算 PEP 508 环境标记。

## 参考资料

[Python 打包指南](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) 说明如何声明可选依赖组。静态检查后仍需在干净环境中逐一测试支持的安装组合。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
