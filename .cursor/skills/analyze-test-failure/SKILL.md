---
name: analyze-test-failure
description: 分析 PyTestFramework 某次 pytest 执行中失败用例的可能原因。结合用例断言目的、当次请求响应、框架日志、本地后端代码、SSH 服务器日志和只读数据库。当用户说「分析失败原因」「排查失败用例」「诊断这次测试失败」「check 失败原因」时使用。
---

# 分析失败用例原因

根据一次 pytest 执行留下的 `run_id` 证据，判断失败用例的可能原因。分析在用户要求之后进行；跑测试本身不会登录服务器，也不会查询数据库。

字段和报告格式见 [`reference.md`](reference.md)。

## 何时使用

用户出现以下意图时使用本 skill：

- 「分析失败原因」
- 「排查失败用例」
- 「诊断这次测试失败」
- 「check 失败原因」

## 输入

| 字段 | 默认 | 说明 |
|------|------|------|
| `run_id` | `latest` | 一次 pytest 执行的 id；未给出时分析最近一次 |
| `project` | 空 | 只分析该项目的失败用例 |
| `case` | 空 | 只分析这一条 pytest nodeid |

没有失败用例时，直接说明该次执行没有失败用例，然后停止。

## 执行步骤

1. 在仓库根目录收集失败证据：

```bash
python .cursor/skills/analyze-test-failure/scripts/collect_run.py --run-id latest
```

可追加 `--project <P>`、`--case <nodeid>`。读取输出中的 manifest、failures、case 详情和 `framework.log`。

2. 对每条失败用例，阅读用例源码、项目 `data/` 下的数据文件、docstring、Allure story/title 和断言行，明确这条用例要验证的行为。

3. 对照该用例的 `assertion`、`traceback`、`exchanges` 和本次 `framework.log`，确认失败发生在 setup 还是 call，以及实际请求和返回。

4. 用失败请求的路径、接口名或异常关键字检索本地后端代码：

```bash
python .cursor/skills/analyze-test-failure/scripts/inspect_backend.py --project <P> --keyword <path-or-symbol>
```

后端代码默认在 `domain/<P>/backend/`，也可由 `projects.<P>.diagnosis.backend.source_dir` 指定。目录不存在时继续分析，并在报告中写明缺少代码证据。若结果含 git 分支或 commit，与配置中的 `branch` / `commit` 对照；不一致时记为部署分支可能不一致。

5. 按该用例的开始/结束时间窗拉取服务器日志：

```bash
python .cursor/skills/analyze-test-failure/scripts/fetch_server_logs.py --project <P> --run-id <run_id> --case <nodeid>
```

脚本只读取 `diagnosis.logs.dirs` 下的文件。退出码为 2 时，把缺失字段告诉用户，不要猜测账号，也不要改用其它方式登录。摘录写入该次 run 的 `evidence/`。

6. 从请求或响应中取出业务主键，做只读查询，核对落库状态是否符合断言预期：

```bash
python .cursor/skills/analyze-test-failure/scripts/query_db.py --project <P> --sql "SELECT ..."
```

只提交 `SELECT` / `SHOW` / `DESCRIBE` / `EXPLAIN`。数据库配置不完整时，记录缺少的字段并继续用已有证据分析。查不到主键时不要编造查询条件。

7. 为每条失败给出原因分类、置信度和证据。分类使用：用例或数据问题、环境或配置、后端缺陷、数据状态、鉴权或依赖超时、部署分支不一致、证据不足。

8. 将完整报告写入 `reports/runs/<run_id>/analysis.md`，并在对话中给出摘要。密码、token、Authorization、Cookie 保持打码。

## 约束

- 只分析，不修改后端代码，不写数据库，不重启服务。
- 不在对话、日志或报告中输出密码、私钥口令或完整密钥。
- 服务器日志和数据库只在本次分析需要时读取。
- 证据互相矛盾时并列写出，并标明置信度为低或中，不要把推测写成已证实结论。
