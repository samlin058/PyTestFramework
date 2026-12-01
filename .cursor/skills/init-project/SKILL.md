---
name: init-project
description: 在 PyTestFramework 中一键初始化新测试项目骨架（目录、配置、占位文件）。当用户说「创建项目」「初始化项目」「一键初始化」并提供项目名、服务地址、DB 连接信息时使用。
---

# 一键初始化项目

在本仓库按现有分层约定，为新业务项目生成可运行的目录骨架，并写入 `service/config/*.yaml` 的 `projects` 配置。

## 何时使用

用户出现以下意图时**必须**使用本 skill：

- 「创建项目 …」
- 「初始化项目 …」
- 「一键初始化 …」
- 明确要求新增 framework 项目目录 / 项目配置

## 必需输入

向用户收集（缺一则追问，勿猜测密码）：

| 字段 | 说明 | 示例 |
|------|------|------|
| `project` | 项目名（目录名与 config key，建议大写字母/数字/下划线） | `DemoAPI` |
| `api_base_url` | 项目服务（API）地址 | `http://127.0.0.1:8000/` |
| `db` | DB 连接账号 | 见下方解析 |

### DB 输入解析（任选一种写法）

1. 单行：`user/password@host:port/database`  
   例：`root/123456@127.0.0.1:3306/demo`
2. 分字段：`host` / `port` / `user` / `password` / `database`
3. 若用户明确说「无 DB / 不启用 DB」→ `db.enabled: false`，其余用占位默认值

### 可选输入

| 字段 | 默认 |
|------|------|
| `ui_base_url` | `""`（空字符串） |
| `env_files` | `dev.yaml` + `test.yaml` + `prod.yaml` 全部写入 |
| `global_var.user` / `password` | `admin` / `123456` |

## 执行方式（优先脚本）

在仓库根目录执行（将参数换成用户值）：

```bash
python .cursor/skills/init-project/scripts/init_project.py \
  --project DemoAPI \
  --api-base-url http://127.0.0.1:8000/ \
  --db-user root \
  --db-password 123456 \
  --db-host 127.0.0.1 \
  --db-port 3306 \
  --db-name demo
```

可选：

```bash
  --ui-base-url http://127.0.0.1:5173/ \
  --no-db \
  --force
```

- 项目已存在且未传 `--force`：脚本失败并提示；**不要**静默覆盖
- 执行成功后，把脚本打印的「已创建路径清单」原样反馈给用户

若无法跑脚本，按下方「手工落盘清单」逐项创建，内容须与脚本模板一致。

## 输出目录约定

`<P>` = 项目名。只创建骨架，**不要**复制 AITF 业务接口/用例内容。

```text
project/<P>/
  requirements/.gitkeep         # 需求文件
  apis/.gitkeep                 # 接口文件（文档/契约原稿等）
domain/assets/api/<P>/
  __init__.py
  api_info/.gitkeep
  function/__init__.py          # __all__ = []
domain/assets/ui/<P>/
  .gitkeep
domain/business/api/<P>/
  __init__.py                   # __all__ = []
domain/business/ui/<P>/
  __init__.py
domain/datafactory/api/<P>/
  __init__.py                   # __all__ = []
domain/datafactory/db/<P>/
  __init__.py                   # __all__ = []
domain/datafactory/ui/<P>/
  __init__.py
testCases/api/<P>/
  data/.gitkeep
testCases/ui/<P>/
  data/.gitkeep
service/config/{dev,test,prod}.yaml
  projects.<P>: ...             # 追加，不删改其他项目
```

说明：`project/<P>/` 存放该项目的需求与接口资料；自动化骨架仍在 `domain/` / `testCases/`。

## 配置写入模板

在每个 `service/config/{dev,test,prod}.yaml` 的 `projects:` 下追加（已存在同名 key 则跳过或需 `--force`）：

```yaml
  <P>:
    api_base_url: <api_base_url>
    ui:
      base_url: <ui_base_url>
    db:
      enabled: true   # --no-db 时为 false
      host: <host>
      port: <port>
      user: <user>
      password: <password>
      database: <database>
    global_var:
      user: admin
      password: "123456"
    notify:
      wecom:
        webhook: ""
      dingtalk:
        webhook: ""
        secret: ""
```

注意 YAML 缩进：`projects` 下二级缩进 2 空格；`password` 等易被解析为数字的值用引号。

## 完成后向用户回报

1. 项目名与写入的配置摘要（API / UI / DB，密码可打码）
2. 新建目录/文件列表
3. 下一步建议（一句即可）：把需求放到 `project/<P>/requirements/`、接口资料放到 `project/<P>/apis/`，再在 `domain/assets/api/<P>/api_info/` 补接口 YAML 并写 `function` / `business` / 用例

## 禁止事项

- 不要改动其他项目（如 AITF）的业务代码
- 不要删除已有 `projects` 项
- 不要把真实密钥写进 skill 文档示例以外的新文件（配置 yaml 除外，那是用户明确提供的项目配置）
- 不要生成完整业务用例或抄 AITF 的 LoginView/UserViewSet 等真实接口
