## 判决：REJECT

### 结论
候选补丁把 `help_option` 的默认值从“在装饰器里直接构造 `Option`”改成“`kwargs.setdefault("cls", HelpOption)` 后交给 `option()`”。这带来两处可复现的行为回归，均与 `help_option` 文档中“`kwargs` 原样传给 `option`”的契约冲突。

### 缺陷 1：`cls=` 被静默覆盖，`help_option(..., cls=Option)` 直接报错
`src/click/decorators.py` 中 `help_option` 现在写的是 `kwargs.setdefault("cls", HelpOption)`，而 `option()` 用 `cls` 决定实例化哪个类。用户显式传入 `cls`（包括 `cls=None`，`option()` 里 `None` 表示默认 `Option`）时，`HelpOption.__init__` 的 `is_flag=True` 等默认值不再生效，`--help` 变成需要参数的选项。

复现（`/tmp/t5.py`）：
```python
import click
from click.testing import CliRunner

@click.command()
@click.help_option("--help", cls=click.Option)
def cli6():
    pass
r = CliRunner().invoke(cli6, ["--help"])
print("cls=Option:", repr(r.output), r.exit_code)
```
原始输出：
```
=== candidate ===
cls=Option: "Error: Option '--help' requires an argument.\n" 2
=== before ===
cls=Option: 'Usage: cli6 [OPTIONS]\n\nOptions:\n  --help  Show this message and exit.\n' 0
```
`cls=None` 同样回归（candidate 报 `requires an argument`，before 正常打印帮助）。`cls=MyOption`（`Option` 子类）也回归。

### 缺陷 2：用户传入的 `callback=` 被静默丢弃
`HelpOption.__init__` 用 `kwargs.setdefault("callback", self.show_help)`，而 `help_option` 不再像原来那样 `kwargs["callback"] = callback` 强制覆盖。于是 `help_option("--help", callback=...)` 的用户回调被忽略，`--help` 仍打印帮助并退出。

复现（`/tmp/t5.py` 第二段）：
```python
@click.command()
@click.help_option("--help", callback=lambda ctx, param, value: print("USER CB", value))
def cli2():
    pass
r = CliRunner().invoke(cli2, ["--help"])
print("user cb:", repr(r.output), r.exit_code)
```
原始输出：
```
=== candidate ===
user cb: 'USER CB True\n' 0
=== before ===
user cb: 'Usage: cli2 [OPTIONS]\n\nOptions:\n  --help  Show this message and exit.\n' 0
```
（before 中 `help_option` 无条件 `kwargs["callback"] = callback`，用户回调被覆盖，行为是打印帮助；candidate 反过来让用户回调生效，改变了既有语义。）

### 测试证据
```
$ PYTHONPATH=src:/tmp/lib python3 -m pytest -q tests
1 failed, 592 passed, 21 skipped, 1 xfailed
$ PYTHONPATH=before/src:/tmp/lib python3 -m pytest -q tests
1 failed, 592 passed, 21 skipped, 1 xfailed
```
唯一失败 `tests/test_utils.py::test_expand_args` 在 before 与 candidate 上完全相同，属环境问题，与补丁无关；现有测试集未覆盖上述两处回归。

### 修复建议
- `help_option` 不应通过 `setdefault("cls", ...)` 注入类；应保留原语义：在装饰器内构造 `HelpOption`（或 `Option`）实例并 `_param_memo`，或至少 `kwargs.pop("cls", None)` 后显式处理，保证 `cls=Option`/`cls=None` 仍得到带 `is_flag/is_eager/expose_value/help` 默认值的选项。
- `callback` 的优先级需与 before 一致（before 是强制覆盖用户回调），或至少在文档中明确并保持向后兼容。

### 剩余限制
- 未运行 mypy/typing 测试（`tests/typing/` 需额外依赖）。
- 未验证 `HelpOption` 作为公开 API 导出后的文档/类型标注一致性。