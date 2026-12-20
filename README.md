# 千智海欧（青岛）人工智能科技有限公司 · H5 官网

移动端优先的单页官网，部署于 GitHub Pages。设计语言参考「克制高级感」排版体系：中性纸感底 + 双点缀（海蓝 / 智金），无渐变、无阴影、无花哨图标。

## 目录结构

```
qianzhi-haiou-h5/
├── templates/index.html  # 中文+英文源模板（改文案改这里）
├── scripts/build_i18n.py # 生成多语言页面
├── i18n/                 # 翻译：zh.json（中文 meta）、en.json（中→英）
├── index.html            # 生成物：中文（含英文副标题）
├── en/index.html         # 生成物：英文
├── sitemap.xml           # 生成物：多语言 sitemap
├── robots.txt            # 生成物
├── assets/
│   ├── css/style.css     # 样式
│   ├── img/              # logo、小琴童海报/图标
│   └── video/            # 小琴童品牌片（网页压缩版）
└── .nojekyll
```

## 多语言

- 当前已上线：**中文（zh-CN）/ English（en）/ 日本語（ja）/ 한국어（ko）/ Español（es）/ Português（pt）/ Français（fr）/ Deutsch（de）**；语言切换器在页头右侧。
- 源模板是 `templates/index.html`，不要直接改 `index.html` 或 `en/index.html`，它们会被重新生成。
- 生成命令：

```bash
python3 scripts/build_i18n.py --all
```

- 新增语言：在 `i18n/` 添加 `<lang>.json`（英文→目标语言），重跑上面的命令；语言切换器、hreflang 和 sitemap 会自动加入该语言。
- 英文文案在 `i18n/en.json`（中文→英文）；中文页面沿用模板里的中英双语排版。
- 8 种语言已全部上线；新增语言时在 `i18n/` 添加 `<lang>.json` 后重跑构建即可。
- 非中文页使用英文字幕版品牌片与英文封面（`xiaoqintong-promo-en.mp4` / `xiaoqintong-promo-poster-en.jpg`）；中文页使用中文原片。
- 非中文页使用英文界面截图（`xiaoqintong-shot-*-en.jpg`）；中文页使用中文截图。

## 部署

仓库根目录即站点根，推送到 `main` 分支后，在仓库 **Settings → Pages** 选择 `main` 分支 `/ (root)` 启用。

## 内容来源

公司名称、企业类型、成立日期、住所、经营范围等公开工商信息，提取自 `company-info/` 下的营业执照 OCR（见 `company-info/千智海欧-工商信息.md`）；法定代表人、统一社会信用代码不在网页展示。
