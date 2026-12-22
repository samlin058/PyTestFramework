# 失败原因分析参考

## 一次执行的证据目录

```text
reports/runs/<run_id>/
  manifest.json
  framework.log
  failures.json
  cases/<safe_nodeid>.json
  screenshots/
  evidence/<safe_nodeid>/server_logs.txt
  analysis.md
```

`reports/runs/latest.txt` 保存最近一次 `run_id`。

`failures.json` 只包含最终仍为 `failed` 或 `error` 的用例。重跑后最终通过的用例不会进入该清单。

## 用例记录字段

| 字段 | 含义 |
|------|------|
| `nodeid` | pytest 用例 id |
| `project` | `testCases/<project>/` 中的项目名 |
| `started_at` / `ended_at` | 该用例本次执行的时间窗 |
| `outcome` | `failed`、`error`、`passed`、`skipped` |
| `when` | 失败阶段，`setup`、`call` 或 `teardown` |
| `assertion` | 断言或异常摘要 |
| `traceback` | 失败堆栈 |
| `exchanges` | 该用例期间的 HTTP 请求/响应摘要，敏感字段已打码 |
| `screenshot` | UI 失败截图相对路径，没有则为空 |
| `attempts` | 含重跑在内的每次尝试 |

## 诊断配置

非敏感项位于 `service/config/<ENV>.yaml` 的 `projects.<P>.diagnosis`。

| 配置 | 用途 |
|------|------|
| `backend.source_dir` | 本地后端代码目录，默认 `domain/<P>/backend` |
| `backend.branch` / `backend.commit` | 当前部署分支或提交，用于核对本地代码 |
| `ssh.host` / `ssh.port` / `ssh.user` | SSH 登录信息 |
| `ssh.auth` | `key` 或 `password` |
| `ssh.key_path` | 私钥路径，`auth: key` 时必填 |
| `ssh.password_env` / `ssh.passphrase_env` | 口令所在环境变量名 |
| `logs.dirs` | 服务器上允许读取的绝对日志目录 |
| `logs.window_seconds` | 用例时间窗前后扩展秒数，默认 30 |
| `db` | 可选只读库连接；省略时复用 `projects.<P>.db` |

口令来源优先级：

1. 配置中的 `password_env` / `passphrase_env` 所指向的环境变量
2. `DIAG_<PROJECT>_SSH_PASSWORD`、`DIAG_<PROJECT>_SSH_PASSPHRASE`、`DIAG_<PROJECT>_DB_PASSWORD`
3. `service/config/diagnosis.secrets.yaml` 中对应项目的 `ssh_password`、`ssh_passphrase`、`db_password`

`diagnosis.secrets.yaml` 已被 git 忽略。样例见 `service/config/diagnosis.secrets.example.yaml`。

## 报告模板

```markdown
# 失败原因分析

- run_id:
- 环境:
- 失败用例数:

## <nodeid>

- 项目:
- 断言目的:
- 失败现象:
- 可能原因:
- 分类:
- 置信度: 高 | 中 | 低
- 证据:
  - 用例与断言:
  - 请求与响应:
  - 框架日志:
  - 后端代码:
  - 服务器日志:
  - 数据库:
- 缺失证据:
```

## 脚本退出码

| 脚本 | 退出码 | 含义 |
|------|--------|------|
| `collect_run.py` | 0 | 已输出收集结果 |
| `collect_run.py` | 1 | 指定 case 在该次失败清单中不存在 |
| `fetch_server_logs.py` | 2 | SSH 或日志目录配置不完整，未连接服务器 |
| `query_db.py` | 1 | SQL 不是只读查询 |
| `query_db.py` | 2 | 数据库配置不完整，未连接 |
