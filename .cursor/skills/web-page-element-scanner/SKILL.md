---
name: web-page-element-scanner
description: 用 Playwright 打开指定 URL，等待页面稳定后扫描全部可见 DOM 元素，生成中文 Key 的元素清单与经验证的 Playwright Locator YAML。当用户说「扫描页面元素」「生成页面元素 YAML」「web-page-element-scanner」「扫描 UI 元素定位」或提供 URL 要求自动采集页面元素时使用。
---

# Web Page Element Scanner

两阶段 Playwright 页面元素扫描：发现 → 验证 → 输出 YAML。用于后续 UI 自动化脚本开发。

## 何时使用

- 「扫描页面元素 / 生成页面元素 YAML」
- 「web-page-element-scanner」
- 用户只给 URL，要求自动识别可见元素并产出可复用定位

## 输入

| 参数 | 必填 | 说明 |
|------|------|------|
| `url` | 是 | 目标页面 URL |
| `wait-ms` | 否 | 稳定判断后再额外等待的毫秒数 |
| `storage-state` | 否 | 已登录的 Playwright `storage_state.json` |
| `user-data-dir` | 否 | 已有登录态的 Chromium 用户目录 |
| `mode` | 否 | `full`（默认）/ `scan` / `validate` |

需要登录时：**优先复用已有登录态**，不要擅自绕过登录验证。

## 执行架构（必须遵守）

```
Phase 1  Element Discovery     scripts/scan_page.py
         → element_inventory.json
Phase 2  Locator Validation    scripts/validate_locators.py
         → validation_results.json
Closing  YAML 生成             scripts/generate_yaml.py
         → <页面>_elements.yaml
```

统一入口：`scripts/run_scanner.py`（`full` 模式在同一浏览器实例内串完两阶段）。

## 快速执行

在仓库根目录：

```bash
# 完整扫描（默认）
python .cursor/skills/web-page-element-scanner/scripts/run_scanner.py \
  --mode full \
  --url "https://example.com" \
  --yaml-output .cursor/skills/web-page-element-scanner/output/example_elements.yaml

# 仅第一阶段
python .cursor/skills/web-page-element-scanner/scripts/scan_page.py \
  --url "https://example.com"

# 仅第二阶段（读已有 inventory，重新打开页面做身份确认）
python .cursor/skills/web-page-element-scanner/scripts/validate_locators.py \
  --inventory .cursor/skills/web-page-element-scanner/output/element_inventory.json

# 从验证结果生成 YAML
python .cursor/skills/web-page-element-scanner/scripts/generate_yaml.py \
  --inventory .cursor/skills/web-page-element-scanner/output/element_inventory.json \
  --validation .cursor/skills/web-page-element-scanner/output/validation_results.json

# 已登录态
python .cursor/skills/web-page-element-scanner/scripts/run_scanner.py \
  --mode full \
  --url "https://example.com/app" \
  --storage-state path/to/storage_state.json
```

可选：`--flat-yaml` 额外写出扁平 `key -> selector` 文件，便于写入 `domain/<项目>/asset/ui/`。

## Agent 工作流

1. 向用户确认 `url`；若需登录，索取 `storage-state` 或 `user-data-dir`，不要猜密码或绕过鉴权。
2. 优先跑 `run_scanner.py --mode full`。
3. 阅读控制台报告与 `output/scan_summary.json`。
4. 若 `page_stable=false`，向用户说明扫描不完整，不要把结果当完整清单。
5. 将 YAML 路径、元素总数、定位成功/失败/歧义数反馈给用户。
6. 对「待人工确认 / 定位失败」项列出，请用户补业务名或稳定属性。

## 扫描与安全约束

- 扫描**整页 DOM 可见元素**（含滚出视口但仍渲染的节点）；长页先滚动触发懒加载。
- **禁止**点击按钮、提交表单、删除数据等有业务副作用的操作。
- 下拉/弹窗/抽屉默认不主动展开，只记录当前已显示内容。
- 隐藏元素（`display:none` / `visibility:hidden` / `opacity:0` / 被隐藏祖先包裹）不入库。
- iframe / Shadow DOM 尽量扫描；失败写入 warnings。iframe 优先 CSS（`iframe#id`），内部定位经 `frame_locator` 验证；CSS 导出为 `iframe#x >> internal:control=enter-frame >> #y`（兼容 `UiPage`）。
- 元素类型结合 Tag、ARIA Role、label、文本、class、交互属性与层级，**不能只看 HTML 标签**。

## 命名规范

中文 Key：`页面区域-元素类型-元素名称[-位置或序号]`

示例：`顶部导航-按钮-登录`、`数据区域-按钮-编辑-第一行`

- Key 唯一；重名用区域/父级/序号区分。
- 禁止无业务含义的 `div1` / `button2`。
- 无法识别业务名时用可见文本或 aria-label；仍不行则「区域-类型-序号」并标 `pending_confirm`。

## Locator 优先级与质量

优先级：`getByRole` → `getByLabel` → `getByPlaceholder` → `getByTestId` → `getByText` → CSS → XPath。

质量分级：

| 级 | 含义 |
|----|------|
| A | 语义化定位，唯一，身份校验通过 |
| B | 稳定属性定位，唯一，身份校验通过 |
| C | CSS 组合，唯一，身份校验通过 |
| D | XPath 或依赖 `nth()` |
| F | 失败 / 身份不一致 / 无法消歧 |

禁止伪造看似可用的 locator。歧义项保留表达式并标记；失败项明确写出。

## 输出

默认目录：`.cursor/skills/web-page-element-scanner/output/`（本地运行产物，已被 gitignore，不要提交）。沉淀到自动化资产时拷贝到 `domain/<项目>/asset/ui/`。

| 文件 | 说明 |
|------|------|
| `element_inventory.json` | 第一阶段元素清单 |
| `validation_results.json` | 第二阶段验证结果 |
| `<页面>_elements.yaml` | 最终 YAML（含摘要、页面元素、歧义/失败/待确认） |
| `scan_summary.json` | 执行摘要 |

报告字段：URL、标题、扫描时间、稳定状态、元素总数、类型统计、定位成功/失败/歧义数、YAML 路径。

## 模块说明

详见 [reference.md](reference.md)。示例 YAML 见 [examples/sample_output.yaml](examples/sample_output.yaml)。
