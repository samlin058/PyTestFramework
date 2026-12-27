---
name: commit-and-push
description: 总结本地修改代码，并给出适当的命名，然后提交到git远程仓库。当用户说「提交代码」「推送远程」「总结改动并提交」「提交到远程仓库」或要求总结本地改动并 commit、push 时使用。
---

# 总结改动并提交到远程

总结本地修改代码，并给出适当的命名，然后提交到git远程仓库。

先分析工作区改动并给出提交名称，向用户确认后，再 commit 并 push。未获确认前禁止执行 `git add`、`git commit`、`git push`。

## 何时使用

用户出现以下意图时使用本 skill：

- 「提交代码」
- 「推送远程」
- 「总结改动并提交」
- 「提交到远程仓库」
- 要求总结本地修改、生成提交说明，并 commit / push

## 阶段一：总结与命名（只读）

在仓库根目录并行执行：

```bash
git status
git diff
git diff --staged
git log -8 --oneline
git rev-parse --abbrev-ref HEAD
git status -sb
```

按结果处理：

1. **无改动**：告知没有可提交内容，结束。不要空提交。
2. **仅未推送的本地提交**：总结这些提交，询问是否推送到远程；确认后再 push。
3. **有未提交改动**：阅读已暂存与未暂存 diff、未跟踪文件，写清改动目的。
4. **疑似密钥**：发现 `.env`、`service/config/diagnosis.secrets.yaml`、密码、token、私钥等时，列出文件并警告，默认排除；用户明确要求纳入时再提交。

### 提交命名

对照 `git log` 的仓库风格起草 **1 条** 提交说明：

- 本仓库现有风格为中文单句，说明「为什么改」，例如：`补充 loan_market 权益查询断言，并预留撞库用例占位。`
- 仓库若使用 `feat:` / `fix:` 等前缀，跟随该风格。
- 聚焦改动目的与影响范围；避免空泛词，如「更新代码」「修改文件」。

向用户展示：

```markdown
## 本地改动总结
- 当前分支：...
- 改动要点：...
- 将纳入的文件：...
- 排除的文件及原因：...

## 建议提交名称
<一句话提交说明>

确认后将 commit 并 push 到远程。是否按此提交？
```

等待用户确认。用户修改名称或排除文件时，按修改后的内容再确认一次。

## 阶段二：确认后提交并推送

仅在用户明确同意后执行（如「确认」「按这个提交」「可以推送」）。

1. 只暂存已确认的相关文件，禁止 `git add -A` / `git add .` 一把梭。
2. 用 HEREDOC 提交（不要改 git config，不要 `--no-verify`）：

```bash
git commit -m "$(cat <<'EOF'
这里写入已确认的提交说明

EOF
)"
```

Windows PowerShell 若无法使用上述 HEREDOC，改用：

```powershell
git commit -m @"
这里写入已确认的提交说明
"@
```

3. 提交成功后推送到当前分支对应远程：

```bash
git push -u origin HEAD
```

4. 再执行 `git status`，向用户反馈：提交说明、commit hash、远程分支、是否推送成功。

## 安全约束

- 不修改 git config；不跳过 hooks。
- 不使用 `--force` / `--force-with-lease`，不对 main/master 做破坏性操作。
- 不执行 `git commit --amend`，除非用户明确要求，且同时满足：HEAD 由本会话创建、提交未被 hook 改写需求以外的内容、提交尚未推送。
- commit 失败或被 hook 拒绝：修复后重新提交，不要 amend。
- 无 upstream 时用 `git push -u origin HEAD`；push 失败时报告原因，不改用 force push。
- 用户只要求总结、只要本地 commit、或明确不要 push 时，停在对应步骤。
