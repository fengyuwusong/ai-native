#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 消息通知系统
支持多种通知渠道：Telegram、邮件、Webhook 等
"""

import os
import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
from pathlib import Path


class NotificationChannel(Enum):
    """通知渠道"""
    TELEGRAM = "telegram"
    EMAIL = "email"
    WEBHOOK = "webhook"
    DISCORD = "discord"
    SLACK = "slack"


class NotificationEvent(Enum):
    """通知事件类型"""
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_FAILED = "workflow_failed"
    ARTIFACT_GENERATED = "artifact_generated"
    QUALITY_SCORE_LOW = "quality_score_low"
    REVIEW_REQUIRED = "review_required"


@dataclass
class NotificationConfig:
    """通知配置"""
    enabled: bool = True
    channels: List[NotificationChannel] = field(default_factory=list)
    
    # Telegram 配置
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    
    # 邮件配置
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from: Optional[str] = None
    email_to: List[str] = field(default_factory=list)
    
    # Webhook 配置
    webhook_url: Optional[str] = None
    webhook_headers: Dict[str, str] = field(default_factory=dict)
    
    # Discord 配置
    discord_webhook_url: Optional[str] = None
    
    # Slack 配置
    slack_webhook_url: Optional[str] = None
    
    # 事件订阅（哪些事件触发通知）
    subscribed_events: List[NotificationEvent] = field(default_factory=lambda: [
        NotificationEvent.WORKFLOW_COMPLETED,
        NotificationEvent.WORKFLOW_FAILED,
        NotificationEvent.QUALITY_SCORE_LOW
    ])
    
    # 质量阈值（低于此分数触发通知）
    quality_threshold: float = 70.0
    
    @classmethod
    def from_env(cls) -> 'NotificationConfig':
        """从环境变量加载配置"""
        config = cls()
        
        # Telegram
        config.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        config.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")
        if config.telegram_bot_token and config.telegram_chat_id:
            config.channels.append(NotificationChannel.TELEGRAM)
        
        # 邮件
        config.smtp_host = os.getenv("SMTP_HOST")
        config.smtp_user = os.getenv("SMTP_USER")
        config.smtp_password = os.getenv("SMTP_PASSWORD")
        config.email_from = os.getenv("EMAIL_FROM")
        email_to = os.getenv("EMAIL_TO", "")
        if email_to:
            config.email_to = [e.strip() for e in email_to.split(",")]
        if config.smtp_host and config.smtp_user and config.email_to:
            config.channels.append(NotificationChannel.EMAIL)
        
        # Webhook
        config.webhook_url = os.getenv("NOTIFICATION_WEBHOOK_URL")
        if config.webhook_url:
            config.channels.append(NotificationChannel.WEBHOOK)
        
        # Discord
        config.discord_webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
        if config.discord_webhook_url:
            config.channels.append(NotificationChannel.DISCORD)
        
        # Slack
        config.slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        if config.slack_webhook_url:
            config.channels.append(NotificationChannel.SLACK)
        
        return config
    
    @classmethod
    def from_file(cls, filepath: Path) -> 'NotificationConfig':
        """从配置文件加载"""
        if not filepath.exists():
            return cls()
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        config = cls()
        config.enabled = data.get('enabled', True)
        
        # 解析 channels
        channels_data = data.get('channels', [])
        config.channels = [NotificationChannel(c) for c in channels_data]
        
        # Telegram
        config.telegram_bot_token = data.get('telegram_bot_token')
        config.telegram_chat_id = data.get('telegram_chat_id')
        
        # 邮件
        config.smtp_host = data.get('smtp_host')
        config.smtp_port = data.get('smtp_port', 587)
        config.smtp_user = data.get('smtp_user')
        config.smtp_password = data.get('smtp_password')
        config.email_from = data.get('email_from')
        config.email_to = data.get('email_to', [])
        
        # Webhook
        config.webhook_url = data.get('webhook_url')
        config.webhook_headers = data.get('webhook_headers', {})
        
        # Discord
        config.discord_webhook_url = data.get('discord_webhook_url')
        
        # Slack
        config.slack_webhook_url = data.get('slack_webhook_url')
        
        # 事件订阅
        events_data = data.get('subscribed_events', [])
        config.subscribed_events = [NotificationEvent(e) for e in events_data]
        
        config.quality_threshold = data.get('quality_threshold', 70.0)
        
        return config
    
    def to_file(self, filepath: Path):
        """保存配置到文件"""
        data = {
            'enabled': self.enabled,
            'channels': [c.value for c in self.channels],
            'telegram_bot_token': self.telegram_bot_token,
            'telegram_chat_id': self.telegram_chat_id,
            'smtp_host': self.smtp_host,
            'smtp_port': self.smtp_port,
            'smtp_user': self.smtp_user,
            'smtp_password': '***' if self.smtp_password else None,  # 不保存密码
            'email_from': self.email_from,
            'email_to': self.email_to,
            'webhook_url': self.webhook_url,
            'webhook_headers': self.webhook_headers,
            'discord_webhook_url': self.discord_webhook_url,
            'slack_webhook_url': self.slack_webhook_url,
            'subscribed_events': [e.value for e in self.subscribed_events],
            'quality_threshold': self.quality_threshold
        }
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


@dataclass
class NotificationMessage:
    """通知消息"""
    event: NotificationEvent
    title: str
    content: str
    project_name: Optional[str] = None
    project_type: Optional[str] = None
    execution_id: Optional[str] = None
    artifacts: List[Dict[str, Any]] = field(default_factory=list)
    quality_scores: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'event': self.event.value,
            'title': self.title,
            'content': self.content,
            'project_name': self.project_name,
            'project_type': self.project_type,
            'execution_id': self.execution_id,
            'artifacts': self.artifacts,
            'quality_scores': self.quality_scores,
            'metadata': self.metadata,
            'timestamp': self.timestamp
        }


class NotificationChannelHandler:
    """通知渠道处理器基类"""
    
    def __init__(self, config: NotificationConfig):
        self.config = config
    
    def send(self, message: NotificationMessage) -> bool:
        """发送通知"""
        raise NotImplementedError
    
    def format_message(self, message: NotificationMessage) -> str:
        """格式化消息"""
        lines = [
            f"🔔 **{message.title}**",
            "",
            message.content,
        ]
        
        if message.project_name:
            lines.append(f"\n📦 **项目**: {message.project_name}")
        
        if message.project_type:
            lines.append(f"📝 **类型**: {message.project_type}")
        
        if message.artifacts:
            lines.append("\n📊 **产物**:")
            for artifact in message.artifacts:
                name = artifact.get('name', '未知')
                score = artifact.get('quality_score')
                if score:
                    lines.append(f"  • {name}: {score}/100")
                else:
                    lines.append(f"  • {name}")
        
        if message.quality_scores:
            lines.append("\n📈 **质量评分**:")
            for dim, score in message.quality_scores.items():
                lines.append(f"  • {dim}: {score}/100")
        
        lines.append(f"\n⏰ {message.timestamp}")
        
        return "\n".join(lines)


class TelegramHandler(NotificationChannelHandler):
    """Telegram 通知处理器"""
    
    def send(self, message: NotificationMessage) -> bool:
        if not self.config.telegram_bot_token or not self.config.telegram_chat_id:
            print("⚠️ Telegram 配置不完整")
            return False
        
        try:
            text = self.format_message(message)
            # 使用 Markdown 格式
            text = text.replace("**", "*")
            
            url = f"https://api.telegram.org/bot{self.config.telegram_bot_token}/sendMessage"
            data = {
                "chat_id": self.config.telegram_chat_id,
                "text": text,
                "parse_mode": "Markdown"
            }
            
            response = requests.post(url, data=data, timeout=10)
            
            if response.status_code == 200:
                print(f"✅ Telegram 通知发送成功")
                return True
            else:
                print(f"❌ Telegram 通知发送失败: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Telegram 通知发送异常: {e}")
            return False


class EmailHandler(NotificationChannelHandler):
    """邮件通知处理器"""
    
    def format_html(self, message: NotificationMessage) -> str:
        """格式化 HTML 邮件"""
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">🔔 {message.title}</h2>
            <p style="color: #666;">{message.content}</p>
        """
        
        if message.project_name:
            html += f"<p><strong>📦 项目:</strong> {message.project_name}</p>"
        
        if message.project_type:
            html += f"<p><strong>📝 类型:</strong> {message.project_type}</p>"
        
        if message.artifacts:
            html += "<h3>📊 产物</h3><ul>"
            for artifact in message.artifacts:
                name = artifact.get('name', '未知')
                score = artifact.get('quality_score')
                if score:
                    html += f"<li>{name}: {score}/100</li>"
                else:
                    html += f"<li>{name}</li>"
            html += "</ul>"
        
        if message.quality_scores:
            html += "<h3>📈 质量评分</h3><ul>"
            for dim, score in message.quality_scores.items():
                html += f"<li>{dim}: {score}/100</li>"
            html += "</ul>"
        
        html += f"<p style=\"color: #999; font-size: 12px;\">⏰ {message.timestamp}</p>"
        html += "</body></html>"
        
        return html
    
    def send(self, message: NotificationMessage) -> bool:
        if not all([self.config.smtp_host, self.config.smtp_user, 
                    self.config.smtp_password, self.config.email_to]):
            print("⚠️ 邮件配置不完整")
            return False
        
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[AI Workflow] {message.title}"
            msg['From'] = self.config.email_from or self.config.smtp_user
            msg['To'] = ", ".join(self.config.email_to)
            
            # 纯文本版本
            text = self.format_message(message)
            msg.attach(MIMEText(text, 'plain', 'utf-8'))
            
            # HTML 版本
            html = self.format_html(message)
            msg.attach(MIMEText(html, 'html', 'utf-8'))
            
            # 发送邮件
            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port) as server:
                server.starttls()
                server.login(self.config.smtp_user, self.config.smtp_password)
                server.sendmail(
                    self.config.email_from or self.config.smtp_user,
                    self.config.email_to,
                    msg.as_string()
                )
            
            print(f"✅ 邮件通知发送成功")
            return True
            
        except Exception as e:
            print(f"❌ 邮件通知发送异常: {e}")
            return False


class WebhookHandler(NotificationChannelHandler):
    """Webhook 通知处理器"""
    
    def send(self, message: NotificationMessage) -> bool:
        if not self.config.webhook_url:
            print("⚠️ Webhook URL 未配置")
            return False
        
        try:
            payload = message.to_dict()
            headers = {
                'Content-Type': 'application/json',
                **self.config.webhook_headers
            }
            
            response = requests.post(
                self.config.webhook_url,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code in [200, 201, 202]:
                print(f"✅ Webhook 通知发送成功")
                return True
            else:
                print(f"❌ Webhook 通知发送失败: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Webhook 通知发送异常: {e}")
            return False


class DiscordHandler(NotificationChannelHandler):
    """Discord 通知处理器"""
    
    def format_discord_message(self, message: NotificationMessage) -> Dict[str, Any]:
        """格式化 Discord 消息（Embed 格式）"""
        # 根据事件类型设置颜色
        color_map = {
            NotificationEvent.WORKFLOW_STARTED: 3447003,      # 蓝色
            NotificationEvent.WORKFLOW_COMPLETED: 3066993,    # 绿色
            NotificationEvent.WORKFLOW_FAILED: 15158332,      # 红色
            NotificationEvent.ARTIFACT_GENERATED: 10181046,   # 紫色
            NotificationEvent.QUALITY_SCORE_LOW: 15105570,    # 橙色
            NotificationEvent.REVIEW_REQUIRED: 15844367,      # 金色
        }
        
        color = color_map.get(message.event, 7506394)
        
        embed = {
            "title": message.title,
            "description": message.content,
            "color": color,
            "timestamp": message.timestamp,
            "fields": []
        }
        
        if message.project_name:
            embed["fields"].append({
                "name": "📦 项目",
                "value": message.project_name,
                "inline": True
            })
        
        if message.project_type:
            embed["fields"].append({
                "name": "📝 类型",
                "value": message.project_type,
                "inline": True
            })
        
        if message.quality_scores:
            scores_text = "\n".join([f"• {k}: {v}/100" 
                                     for k, v in message.quality_scores.items()])
            embed["fields"].append({
                "name": "📈 质量评分",
                "value": scores_text,
                "inline": False
            })
        
        return {"embeds": [embed]}
    
    def send(self, message: NotificationMessage) -> bool:
        if not self.config.discord_webhook_url:
            print("⚠️ Discord Webhook URL 未配置")
            return False
        
        try:
            payload = self.format_discord_message(message)
            response = requests.post(
                self.config.discord_webhook_url,
                json=payload,
                timeout=10
            )
            
            if response.status_code in [200, 204]:
                print(f"✅ Discord 通知发送成功")
                return True
            else:
                print(f"❌ Discord 通知发送失败: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Discord 通知发送异常: {e}")
            return False


class SlackHandler(NotificationChannelHandler):
    """Slack 通知处理器"""
    
    def format_slack_message(self, message: NotificationMessage) -> Dict[str, Any]:
        """格式化 Slack 消息（Block Kit 格式）"""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔔 {message.title}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": message.content
                }
            }
        ]
        
        if message.project_name or message.project_type:
            fields = []
            if message.project_name:
                fields.append({
                    "type": "mrkdwn",
                    "text": f"*项目:*\n{message.project_name}"
                })
            if message.project_type:
                fields.append({
                    "type": "mrkdwn",
                    "text": f"*类型:*\n{message.project_type}"
                })
            
            blocks.append({
                "type": "section",
                "fields": fields
            })
        
        if message.quality_scores:
            scores_text = "\n".join([f"• *{k}*: {v}/100" 
                                     for k, v in message.quality_scores.items()])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"📈 *质量评分*\n{scores_text}"
                }
            })
        
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"⏰ {message.timestamp}"
                }
            ]
        })
        
        return {"blocks": blocks}
    
    def send(self, message: NotificationMessage) -> bool:
        if not self.config.slack_webhook_url:
            print("⚠️ Slack Webhook URL 未配置")
            return False
        
        try:
            payload = self.format_slack_message(message)
            response = requests.post(
                self.config.slack_webhook_url,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"✅ Slack 通知发送成功")
                return True
            else:
                print(f"❌ Slack 通知发送失败: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Slack 通知发送异常: {e}")
            return False


class NotificationManager:
    """通知管理器"""
    
    def __init__(self, config: Optional[NotificationConfig] = None):
        self.config = config or NotificationConfig.from_env()
        self.handlers: Dict[NotificationChannel, NotificationChannelHandler] = {}
        self._init_handlers()
        self._notification_history: List[Dict[str, Any]] = []
    
    def _init_handlers(self):
        """初始化处理器"""
        if NotificationChannel.TELEGRAM in self.config.channels:
            self.handlers[NotificationChannel.TELEGRAM] = TelegramHandler(self.config)
        
        if NotificationChannel.EMAIL in self.config.channels:
            self.handlers[NotificationChannel.EMAIL] = EmailHandler(self.config)
        
        if NotificationChannel.WEBHOOK in self.config.channels:
            self.handlers[NotificationChannel.WEBHOOK] = WebhookHandler(self.config)
        
        if NotificationChannel.DISCORD in self.config.channels:
            self.handlers[NotificationChannel.DISCORD] = DiscordHandler(self.config)
        
        if NotificationChannel.SLACK in self.config.channels:
            self.handlers[NotificationChannel.SLACK] = SlackHandler(self.config)
    
    def should_notify(self, event: NotificationEvent) -> bool:
        """判断是否应该发送通知"""
        if not self.config.enabled:
            return False
        return event in self.config.subscribed_events
    
    def notify(self, message: NotificationMessage) -> Dict[str, bool]:
        """发送通知到所有配置的渠道"""
        if not self.should_notify(message.event):
            print(f"🔕 事件 {message.event.value} 未订阅，跳过通知")
            return {}
        
        results = {}
        
        for channel, handler in self.handlers.items():
            try:
                success = handler.send(message)
                results[channel.value] = success
            except Exception as e:
                print(f"❌ {channel.value} 通知发送异常: {e}")
                results[channel.value] = False
        
        # 记录通知历史
        self._notification_history.append({
            'timestamp': datetime.now().isoformat(),
            'event': message.event.value,
            'channels': results
        })
        
        return results
    
    def notify_async(self, message: NotificationMessage):
        """异步发送通知"""
        thread = threading.Thread(target=self.notify, args=(message,))
        thread.daemon = True
        thread.start()
    
    # ========== 便捷方法 ==========
    
    def notify_workflow_started(
        self,
        project_name: str,
        project_type: str,
        execution_id: Optional[str] = None
    ) -> Dict[str, bool]:
        """通知工作流开始"""
        message = NotificationMessage(
            event=NotificationEvent.WORKFLOW_STARTED,
            title="工作流开始",
            content=f"项目「{project_name}」的工作流已开始执行",
            project_name=project_name,
            project_type=project_type,
            execution_id=execution_id
        )
        return self.notify(message)
    
    def notify_workflow_completed(
        self,
        project_name: str,
        project_type: str,
        artifacts: List[Dict[str, Any]],
        quality_scores: Optional[Dict[str, float]] = None,
        execution_id: Optional[str] = None
    ) -> Dict[str, bool]:
        """通知工作流完成"""
        # 计算平均质量分数
        avg_score = None
        if quality_scores:
            avg_score = sum(quality_scores.values()) / len(quality_scores)
        
        content = f"项目「{project_name}」的工作流已完成"
        if avg_score is not None:
            content += f"，平均质量评分: {avg_score:.1f}/100"
        
        message = NotificationMessage(
            event=NotificationEvent.WORKFLOW_COMPLETED,
            title="✅ 工作流完成",
            content=content,
            project_name=project_name,
            project_type=project_type,
            execution_id=execution_id,
            artifacts=artifacts,
            quality_scores=quality_scores or {}
        )
        return self.notify(message)
    
    def notify_workflow_failed(
        self,
        project_name: str,
        error_message: str,
        execution_id: Optional[str] = None
    ) -> Dict[str, bool]:
        """通知工作流失败"""
        message = NotificationMessage(
            event=NotificationEvent.WORKFLOW_FAILED,
            title="❌ 工作流失败",
            content=f"项目「{project_name}」的工作流执行失败\n错误: {error_message}",
            project_name=project_name,
            execution_id=execution_id
        )
        return self.notify(message)
    
    def notify_quality_low(
        self,
        project_name: str,
        artifact_name: str,
        quality_score: float,
        threshold: float
    ) -> Dict[str, bool]:
        """通知质量分数过低"""
        message = NotificationMessage(
            event=NotificationEvent.QUALITY_SCORE_LOW,
            title="⚠️ 质量评分过低",
            content=f"产物「{artifact_name}」的质量评分 ({quality_score:.1f}) 低于阈值 ({threshold})",
            project_name=project_name,
            quality_scores={artifact_name: quality_score}
        )
        return self.notify(message)
    
    def get_notification_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取通知历史"""
        return self._notification_history[-limit:]
    
    def save_history(self, filepath: Path):
        """保存通知历史到文件"""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self._notification_history, f, indent=2, ensure_ascii=False)


# ========== 全局通知管理器 ==========

_notification_manager: Optional[NotificationManager] = None


def get_notification_manager(config: Optional[NotificationConfig] = None) -> NotificationManager:
    """获取全局通知管理器"""
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager(config)
    return _notification_manager


def init_notification(config: Optional[NotificationConfig] = None) -> NotificationManager:
    """初始化通知系统"""
    global _notification_manager
    _notification_manager = NotificationManager(config)
    return _notification_manager


# ========== 便捷函数 ==========

def notify_workflow_started(*args, **kwargs):
    return get_notification_manager().notify_workflow_started(*args, **kwargs)


def notify_workflow_completed(*args, **kwargs):
    return get_notification_manager().notify_workflow_completed(*args, **kwargs)


def notify_workflow_failed(*args, **kwargs):
    return get_notification_manager().notify_workflow_failed(*args, **kwargs)


def notify_quality_low(*args, **kwargs):
    return get_notification_manager().notify_quality_low(*args, **kwargs)


if __name__ == "__main__":
    # 测试通知系统
    print("🔔 测试通知系统...")
    
    # 从环境变量加载配置
    manager = get_notification_manager()
    
    print(f"📋 已配置的通知渠道: {[c.value for c in manager.config.channels]}")
    print(f"📋 订阅的事件: {[e.value for e in manager.config.subscribed_events]}")
    
    # 测试工作流完成通知
    results = manager.notify_workflow_completed(
        project_name="测试项目",
        project_type="web_app",
        artifacts=[
            {"name": "需求文档", "quality_score": 95},
            {"name": "设计稿", "quality_score": 88}
        ],
        quality_scores={
            "完整性": 95,
            "正确性": 90,
            "清晰度": 88
        }
    )
    
    print(f"📊 通知结果: {results}")
