#!/bin/bash
# AI Native Workflow MVP - Review 脚本
# 每 30 分钟自动执行，检查项目状态并推进优化

set -e

PROJECT_DIR="/root/.openclaw/workspace/projects/ai-native-workflow-mvp"
REVIEW_STATE="$PROJECT_DIR/REVIEW_STATE.md"
LOG_FILE="$PROJECT_DIR/review.log"
TELEGRAM_CHAT="2132726214"

# 日志函数
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S UTC')] $1" | tee -a "$LOG_FILE"
}

# 发送 Telegram 消息
send_telegram() {
    local message="$1"
    # 通过 OpenClaw message 工具发送（由调用方处理）
    echo "TELEGRAM_MESSAGE: $message"
}

log "========================================"
log "AI Native Workflow MVP - Review 开始"
log "========================================"

# 检查项目目录
if [ ! -d "$PROJECT_DIR" ]; then
    log "❌ 错误：项目目录不存在"
    exit 1
fi

# 检查关键文件
log "📁 检查项目文件..."
files_ok=true
for file in "workflow.py" "ACTION_PLAN.md" "REVIEW_STATE.md"; do
    if [ -f "$PROJECT_DIR/$file" ] || [ -f "$PROJECT_DIR/mvp-impl/$file" ]; then
        log "  ✅ $file 存在"
    else
        log "  ⚠️ $file 不存在"
        files_ok=false
    fi
done

# 检查产物输出
log "📦 检查产物输出..."
output_dir="$PROJECT_DIR/mvp-impl/output"
if [ -d "$output_dir" ]; then
    file_count=$(find "$output_dir" -type f | wc -l)
    log "  ✅ 产物目录存在，包含 $file_count 个文件"
else
    log "  ⚠️ 产物目录不存在"
fi

# 检查 Web 服务状态
log "🌐 检查 Web 服务..."
if pgrep -f "app.py" > /dev/null 2>&1 || pgrep -f "uvicorn" > /dev/null 2>&1; then
    log "  ✅ Web 服务运行中"
else
    log "  ⚠️ Web 服务未运行"
fi

# 检查环境变量
log "🔐 检查 LLM 配置..."
if [ -n "$OPENAI_API_KEY" ]; then
    log "  ✅ OPENAI_API_KEY 已配置"
else
    log "  ⚠️ OPENAI_API_KEY 未配置"
fi

if [ -n "$ANTHROPIC_API_KEY" ]; then
    log "  ✅ ANTHROPIC_API_KEY 已配置"
else
    log "  ⚠️ ANTHROPIC_API_KEY 未配置"
fi

# 输出状态摘要
log ""
log "========================================"
log "Review 完成"
log "========================================"

# 输出 Telegram 通知内容（由调用方处理）
echo ""
echo "=== TELEGRAM_NOTIFICATION_START ==="
echo "🔄 AI Native Workflow MVP Review 完成"
echo ""
echo "📊 状态摘要："
echo "• 文件完整性: $([ "$files_ok" = true ] && echo '✅' || echo '⚠️')"
echo "• 产物数量: $(find "$output_dir" -type f 2>/dev/null | wc -l || echo '0')"
echo "• Web服务: $(pgrep -f "app.py\|uvicorn" > /dev/null 2>&1 && echo '✅ 运行中' || echo '⚠️ 未运行')"
echo ""
echo "下次 Review: 30 分钟后"
echo "=== TELEGRAM_NOTIFICATION_END ==="
