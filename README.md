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

### 自有服务器发布（123.56.117.253，Caddy）

```bash
./scripts/deploy.sh                  # 构建 + 上传 + 切 current 软链 + 自检
./scripts/deploy.sh list             # 查看服务器上的版本（* 为当前）
./scripts/deploy.sh rollback [版本]  # 回滚到上一版 / 指定版本
```

- 脚本会先跑 `build_i18n.py --all --site "$SITE_URL"`，只上传运行站点需要的文件（排除 `templates/ scripts/ i18n/ shot-*.png` 等），发布到服务器 `/srv/www/qianzhi-haiou/releases/<时间戳>/`，原子切换 `current` 软链，默认保留最近 5 个版本。
- 域名就绪后：`SITE_URL=https://新域名/ ./scripts/deploy.sh`，并把 `/opt/caddy/Caddyfile` 的 `:80` 改为 `新域名 { ... }`（Caddy 自动申请 HTTPS）。
- 服务器端配置在 `/opt/caddy/`（`docker-compose.yml` + `Caddyfile`），Caddy 以 host 网络运行，站点目录 `/srv/www` 只读挂载。

### 新增静态站点

一个 Caddy 进程独占 80/443，按域名分发；每个站点在 `/opt/caddy/Caddyfile` 里加一块，root 指向 `/srv/www/<站点>/current`，再 `import static_site`（公共的 gzip、file_server、安全头都在这个 snippet 里）：

```caddyfile
# 域名下来前先用临时端口（需在安全组放行），验证后再换成域名
:8081 {
	root * /srv/www/<站点>/current
	import static_site
}
```

发布时用 `SITE_NAME=<站点> SITE_URL=<访问地址>/ ./scripts/deploy.sh`，脚本会建好 `releases/` 并切换 `current`。改完 Caddyfile 后 `docker exec caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` 再 `reload`。

## 内容来源

公司名称、企业类型、成立日期、住所、经营范围等公开工商信息，提取自 `company-info/` 下的营业执照 OCR（见 `company-info/千智海欧-工商信息.md`）；法定代表人、统一社会信用代码不在网页展示。
