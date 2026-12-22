# web-page-element-scanner 参考

## 目录结构

```
web-page-element-scanner/
├── SKILL.md
├── reference.md
├── examples/
│   └── sample_output.yaml
├── output/                      # 运行产物（已 gitignore，不入库）
└── scripts/
    ├── run_scanner.py           # full | scan | validate
    ├── scan_page.py             # Phase 1
    ├── validate_locators.py     # Phase 2
    ├── generate_yaml.py         # YAML 收尾
    ├── paths.py
    └── lib/
        ├── browser.py           # Chromium 启动 / storage_state
        ├── stability.py         # 加载与稳定性判断
        ├── dom_scan.js          # 浏览器内 DOM 采集
        ├── scanner.py           # 滚动懒加载 + 采集编排
        ├── classifier.py        # 元素类型识别
        ├── region.py            # 页面区域推断
        ├── naming.py            # 中文 Key
        ├── locators.py          # 候选 Locator
        ├── validator.py         # 实机验证与质量分级
        ├── yaml_writer.py       # YAML 输出
        ├── report.py            # 摘要
        └── models.py
```

## 稳定性流程

1. Chromium 打开 URL  
2. `DOMContentLoaded`  
3. 有界等待 `networkidle`（默认 8s，超时不阻塞）  
4. fonts ready（最多 3s）  
5. 短暂动画 settle  
6. 主内容启发式（文本/节点数）  
7. 文档高度 + landmark 采样布局稳定  
8. 可选 `--wait-ms`  
9. 整页滚动触发懒加载后回顶，再扫描  

不稳定时：`page_stable=false`，摘要中说明原因，结果视为不完整。

## inventory 字段（摘要）

每个元素含：`element_id`、`tag`、`element_type`、`region`、`key`、`name_zh`、ARIA/文本/class/id、`bbox`、`xpath`、`css_path`、`occluded`、`in_iframe`、`in_shadow`、`candidate_locators`、`pending_confirm`。

## YAML 结构

```yaml
扫描摘要:
  url: ...
  title: ...
  page_stable: true
  element_total: 120
  locator_passed: 100
  locator_ambiguous: 5
  locator_failed: 15
页面元素:
  顶部导航-按钮-登录:
    locator: "page.getByRole('button', { name: '登录', exact: true })"
    type: Button
    region: 顶部导航
    quality: A
    validation: passed
存在定位歧义: {}
定位失败: {}
待人工确认: {}
```

`--flat` / `--flat-yaml`：仅输出 `中文Key: selector字符串`，便于拷贝到 `domain/<项目>/asset/ui/<页>.yaml`（若 locator 为 `page.locator("css")` 则提取 css；语义化表达式需人工适配 `UiPage`）。

## 与 PyTestFramework 的关系

本仓库 `UiPage` 当前以 **CSS / enter-frame 字符串** 为主。本 Skill 默认产出 Playwright 语义化表达式字符串，便于评审与复用；写入框架资产时建议：

1. 使用 `--flat-yaml`，优先保留 CSS/`#id`/`[aria-label]` 类定位；或  
2. 人工将 `getByRole` 等改写为框架可用的 selector。

**iframe**：扫描器优先用 CSS 选 iframe（`iframe#id` > `iframe[name]` > `src`），内部元素验证走 `frame_locator`。CSS/xpath 导出为 UiPage 可直接用的：

`iframe#login2025-content >> internal:control=enter-frame >> #mobile-number`

语义化策略导出为：`page.frame_locator("iframe#...").getByRole(...)`。

## CLI 参数速查

| 参数 | 适用 | 说明 |
|------|------|------|
| `--url` | full/scan | 目标地址 |
| `--mode` | run_scanner | full/scan/validate |
| `--wait-ms` | 全部 | 额外等待 |
| `--storage-state` | 全部 | 登录态 JSON |
| `--user-data-dir` | 全部 | 持久化用户目录 |
| `--headed` | 全部 | 有头模式 |
| `--skip-lazy-scroll` | scan/full | 跳过懒加载滚动 |
| `--inventory` | validate/yaml | 中间文件路径 |
| `--yaml-output` | full/validate | YAML 路径 |
| `--flat-yaml` | full/validate | 额外扁平 YAML |
