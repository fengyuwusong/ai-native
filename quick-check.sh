#!/bin/bash
# 快速检查脚本

echo "🔍 AI Native Workflow MVP - 快速检查"
echo "========================================"

# 1. 检查服务状态
echo ""
echo "📊 服务状态:"
lsof -i :40399 -i :8080 | grep LISTEN && echo "✅ 服务运行中" || echo "❌ 服务未运行"

# 2. 检查健康状态
echo ""
echo "🏥 健康检查:"
curl -s http://localhost:40399/api/health | grep -q "healthy" && echo "✅ 稳定版 (40399): 健康" || echo "❌ 稳定版 (40399): 异常"
curl -s http://localhost:8080/api/health | grep -q "healthy" && echo "✅ 开发版 (8080): 健康" || echo "❌ 开发版 (8080): 异常"

# 3. 检查配置
echo ""
echo "⚙️  配置检查:"
[ -f .env ] && echo "✅ 环境变量文件存在" || echo "⚠️  环境变量文件不存在"
grep -q "GLM_API_KEY" .env 2>/dev/null && echo "✅ GLM API Key 已配置" || echo "❌ GLM API Key 未配置"

# 4. 测试 WebSocket
echo ""
echo "🔌 WebSocket 测试:"
python3 /tmp/test_quick.py 2>&1 | grep -q "连接成功" && echo "✅ WebSocket 连接正常" || echo "❌ WebSocket 连接失败"

# 5. 检查日志
echo ""
echo "📋 日志文件:"
[ -f mvp-web/logs/stable.log ] && echo "✅ 稳定版日志存在" || echo "⚠️  稳定版日志不存在"
[ -f mvp-web/logs/dev.log ] && echo "✅ 开发版日志存在" || echo "⚠️  开发版日志不存在"

echo ""
echo "========================================"
echo "✅ 检查完成！"
echo ""
echo "访问地址："
echo "  稳定版: http://localhost:40399"
echo "  开发版: http://localhost:8080"
echo ""
