---
name: clear-project
description: 在 PyTestFramework 中一键清除指定测试项目（仅删除该项目目录与 projects 配置项，不影响其它项目）。当用户说「清除项目」「删除项目」「移除项目」「一键清除」并给出项目名时使用。
---

# 一键清除项目

删除指定项目的目录骨架与 `service/config/*.yaml` 中对应的 `projects.<P>` 配置；**严禁**改动或删除其它项目。

## 何时使用

用户出现以下意图时**必须**使用本 skill：

- 「清除项目 …」
- 「删除项目 …」
- 「移除项目 …」
- 「一键清除 …」

## 必需输入

| 字段 | 说明 |
|------|------|
| `project` | 要清除的项目名（与目录名 / config key 完全一致） |

缺项目名则追问。执行前向用户确认一次（用户已明确写出「清除/删除 xxx」可视为已确认）。

## 执行方式（优先脚本）

在仓库根目录执行：

```bash
python .cursor/skills/clear-project/scripts/clear_project.py --project DemoAPI --yes
```

可选：

```bash
# 仅预览，不删除
python .cursor/skills/clear-project/scripts/clear_project.py --project DemoAPI --dry-run
```

- 未传 `--yes` 且非 `--dry-run`：脚本退出并提示；**不要**绕过确认直接删
- 成功后把脚本输出的删除清单原样反馈给用户

## 允许删除的范围（仅这些）

`<P>` 必须与项目名**完全相等**（大小写敏感）：

```text
project/<P>/                    # 含 requirements/、apis/ 及其中文件
domain/assets/api/<P>/
domain/assets/ui/<P>/
domain/business/api/<P>/
domain/business/ui/<P>/
domain/datafactory/api/<P>/
domain/datafactory/db/<P>/
domain/datafactory/ui/<P>/
testCases/api/<P>/
testCases/ui/<P>/
service/config/{dev,test,prod}.yaml  → 仅移除 projects.<P> 块
```

## 安全规则（必须遵守）

1. **只删目标项目**：路径末级目录名必须等于 `<P>`；不得递归清理兄弟目录
2. **不动其它 projects**：配置编辑只移除 `projects.<P>`，保留其余项目与全部注释
3. **不碰框架层**：禁止删除根目录 `project/` 本身（只删其下的 `<P>/`）、`service/`（除上述 yaml 内单项目块）、`pytest.ini`、`requirements.txt`、公共 `conftest.py` 等
4. **遗留扁平文件**：`domain/datafactory/db/*.py`（无项目子目录）默认**不删**；若用户坚持清 AITF 且点名这些文件，先确认再单独处理
5. **名称校验**：拒绝空名、路径分隔符、`.` / `..`

## 完成后向用户回报

1. 已删除的目录列表
2. 已改动的配置文件
3. 若目标本就不存在：说明「无匹配目录/配置」，不要报错吓唬用户
