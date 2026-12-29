#!/usr/bin/env bash
# 发布静态站点到云服务器（Caddy 在 :80/:443 提供服务）
#
# 用法:
#   ./scripts/deploy.sh                  # 构建并发布当前站点
#   ./scripts/deploy.sh rollback [版本]  # 回滚到上一个 / 指定版本
#   ./scripts/deploy.sh list             # 列出服务器上的版本
#
# 环境变量（均有默认值）:
#   DEPLOY_HOST   目标服务器        默认 root@123.56.117.253
#   SITE_NAME     站点目录名        默认 qianzhi-haiou
#   SITE_URL      站点对外地址      默认 http://123.56.117.253/ （域名就绪后改成 https://新域名/）
#   REMOTE_ROOT   服务器站点根      默认 /srv/www
#   KEEP          保留版本数        默认 5
#   PYTHON        构建用 Python     默认 python3
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEPLOY_HOST="${DEPLOY_HOST:-root@123.56.117.253}"
SITE_NAME="${SITE_NAME:-qianzhi-haiou}"
SITE_URL="${SITE_URL:-http://123.56.117.253/}"
REMOTE_ROOT="${REMOTE_ROOT:-/srv/www}"
KEEP="${KEEP:-5}"
PYTHON="${PYTHON:-python3}"
MARKER="千智海欧"

BASE="$REMOTE_ROOT/$SITE_NAME"
REMOTE_RELEASES="$BASE/releases"

# 只上传运行站点需要的文件；源码、截图、脚本、git 元数据不进服务器
EXCLUDES=(
  --exclude '.git/'
  --exclude '.box-agent/'
  --exclude '.box-agent-scratch/'
  --exclude 'templates/'
  --exclude 'scripts/'
  --exclude 'i18n/'
  --exclude 'README.md'
  --exclude 'shot-*.png'
  --exclude 'ocr_*.png'
  --exclude '*.pyc'
  --exclude '__pycache__/'
)

remote() { ssh -o BatchMode=yes "$DEPLOY_HOST" "$@"; }

switch_to() { # $1 = releases/ 下的版本目录名
  remote "set -e
    cd '$BASE'
    test -d 'releases/$1'
    ln -sfn 'releases/$1' current.tmp
    mv -T current.tmp current"
}

prune() { # 保留最新 KEEP 个版本，且永不删除 current 指向的版本
  remote "set -e
    cd '$REMOTE_RELEASES'
    current=\$(basename \"\$(readlink '$BASE/current')\")
    n=0
    for r in \$(ls -1d */ | sed 's#/\$##' | sort -r); do
      n=\$((n + 1))
      if [ \"\$r\" = \"\$current\" ] || [ \$n -le $KEEP ]; then continue; fi
      rm -rf -- \"\$r\"
    done"
}

check() { # 服务器本机经 Caddy 自检：首页含标记、英文页与样式表可访问、与本地构建一致
  remote "set -e
    curl -fsS -m 5 -o /tmp/deploy-check.html http://127.0.0.1/
    grep -q '$MARKER' /tmp/deploy-check.html
    rm -f /tmp/deploy-check.html
    curl -fsS -m 5 -o /dev/null http://127.0.0.1/en/
    curl -fsS -m 5 -o /dev/null http://127.0.0.1/assets/css/style.css
    [ \"\$(sha256sum '$BASE/current/index.html' | cut -d' ' -f1)\" = '$1' ]"
}

do_deploy() {
  cd "$ROOT"
  echo "[1/5] 构建多语言页面 (SITE_URL=$SITE_URL)"
  "$PYTHON" scripts/build_i18n.py --all --site "$SITE_URL"

  local ts rel sha
  ts="$(date +%Y%m%d-%H%M%S)"
  rel="$ts"
  if remote "test -e '$REMOTE_RELEASES/$rel'"; then rel="$ts-$$"; fi
  if command -v sha256sum >/dev/null 2>&1; then
    sha="$(sha256sum index.html | cut -d' ' -f1)"
  else
    sha="$(shasum -a 256 index.html | cut -d' ' -f1)"
  fi

  echo "[2/5] 上传到 $DEPLOY_HOST:$REMOTE_RELEASES/$rel"
  remote "mkdir -p '$REMOTE_RELEASES/$rel'"
  rsync -az --delete "${EXCLUDES[@]}" "$ROOT/" "$DEPLOY_HOST:$REMOTE_RELEASES/$rel/"

  echo "[3/5] 切换 current -> releases/$rel"
  switch_to "$rel"

  echo "[4/5] 清理旧版本（保留 $KEEP 个）"
  prune

  echo "[5/5] 自检"
  check "$sha"
  echo "发布完成: $SITE_URL  (版本 $rel)"
}

do_rollback() {
  local target="${1:-}"
  if [ -z "$target" ]; then
    target="$(remote "cd '$REMOTE_RELEASES' && cur=\$(basename \"\$(readlink '$BASE/current')\"); ls -1d */ | sed 's#/\$##' | sort -r | grep -vx \"\$cur\" | head -1")"
  fi
  if [ -z "$target" ]; then
    echo "没有可回滚的版本" >&2
    exit 1
  fi
  echo "回滚 current -> releases/$target"
  switch_to "$target"
  local sha
  sha="$(remote "sha256sum '$BASE/current/index.html' | cut -d' ' -f1")"
  check "$sha"
  echo "回滚完成: $SITE_URL  (版本 $target)"
}

do_list() {
  remote "cd '$REMOTE_RELEASES' && cur=\$(basename \"\$(readlink '$BASE/current')\"); for r in \$(ls -1d */ | sed 's#/\$##' | sort -r); do [ \"\$r\" = \"\$cur\" ] && echo \"* \$r\" || echo \"  \$r\"; done"
}

case "${1:-deploy}" in
  deploy) do_deploy ;;
  rollback) do_rollback "${2:-}" ;;
  list) do_list ;;
  *) echo "用法: $0 [deploy|rollback [版本]|list]" >&2; exit 2 ;;
esac
