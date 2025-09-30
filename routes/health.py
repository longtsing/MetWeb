# ==================================================
# 健康检查相关端点 - 使用 Router 分层
# ==================================================

"""
系统健康检查相关端点
用于监控API服务状态，使用 LiteStar Router 实现路由分层
"""

import time
import subprocess
import platform
from datetime import datetime
from typing import Optional
from litestar import Router, get
from litestar.exceptions import HTTPException

# ==================================================
# 健康检查端点函数定义
# ==================================================

@get(
    "",  # 完整路径: /api/health
    summary="健康检查",
    description="API健康状态检查"
)
async def health_check() -> dict:
    """API健康检查"""
    return {
        "status": "healthy",
        "message": "API正常运行",
        "timestamp": datetime.now().isoformat(),
        "uptime": "运行中"
    }

@get(
    "/status",  # 完整路径: /api/health/status
    summary="详细状态检查",
    description="获取系统详细状态信息"
)
async def detailed_status() -> dict:
    """详细的系统状态检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system": {
            "memory": "正常",
            "cpu": "正常",
            "disk": "正常"
        },
        "database": {
            "connection": "模拟连接正常",
            "status": "healthy"
        },
        "external_services": {
            "api_gateway": "正常",
            "cache": "正常"
        }
    }

@get(
    "/ping",  # 完整路径: /api/health/ping
    summary="网络连通性检查",
    description="对指定的IP地址或域名进行ping测试，如果未指定目标则进行简单的pong响应"
)
async def ping(target: str= "127.0.0.1", count: int = 4) -> dict:
    """
    网络ping检查
    
    Args:
        target: 要ping的目标IP地址或域名（可选）
        count: ping的次数（默认4次，最大10次）
        
    Returns:
        包含ping结果的字典
    """
    # 如果没有指定目标，返回简单的pong响应
    if not target:
        return {
            "ping": "pong", 
            "timestamp": time.time(),
            "message": "服务正常响应"
        }
    
    # 验证count参数
    if count < 1 or count > 10:
        raise HTTPException(
            status_code=400, 
            detail="ping次数必须在1-10之间"
        )
    
    try:
        # 根据操作系统确定ping命令参数
        system = platform.system().lower()
        if system == "windows":
            # Windows: ping -n count target
            cmd = ["ping", "-n", str(count), target]
        else:
            # Linux/macOS: ping -c count target
            cmd = ["ping", "-c", str(count), target]
        
        # 执行ping命令
        start_time = time.time()
        
        # Windows系统需要特殊处理编码
        if system == "windows":
            # Windows命令行默认使用GBK编码
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                encoding='gbk',  # Windows使用GBK编码
                errors='replace'
            )
        else:
            # Linux/macOS使用UTF-8编码
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                encoding='utf-8',
                errors='replace'
            )
        
        end_time = time.time()
        
        # 解析ping结果
        output_lines = result.stdout.strip().split('\n')
        error_lines = result.stderr.strip().split('\n') if result.stderr else []
        
        # 判断ping是否成功
        success = result.returncode == 0
        
        # 提取关键信息
        stats = {
            "packets_sent": count,
            "packets_received": 0,
            "packet_loss": "100%",
            "avg_time": None,
            "min_time": None,
            "max_time": None
        }
        
        if success and output_lines:
            # 尝试从输出中提取统计信息
            for line in output_lines:
                line_lower = line.lower()
                # Windows中文格式：已发送 = 4，已接收 = 4，丢失 = 0 (0% 丢失)
                if "已发送" in line and "已接收" in line:
                    try:
                        parts = line.split('，')
                        sent = int(parts[0].split('=')[1].strip())
                        received = int(parts[1].split('=')[1].strip())
                        stats["packets_sent"] = sent
                        stats["packets_received"] = received
                        loss_percent = round((sent - received) / sent * 100, 1) if sent > 0 else 100
                        stats["packet_loss"] = f"{loss_percent}%"
                    except:
                        pass
                # Windows英文格式：Packets: Sent = 4, Received = 4, Lost = 0 (0% loss)
                elif "packets:" in line_lower and "sent" in line_lower:
                    try:
                        # 解析 "Sent = 4, Received = 4, Lost = 0"
                        parts = line.split(',')
                        sent = int([p for p in parts if 'sent' in p.lower()][0].split('=')[1].strip())
                        received = int([p for p in parts if 'received' in p.lower()][0].split('=')[1].strip())
                        stats["packets_sent"] = sent
                        stats["packets_received"] = received
                        loss_percent = round((sent - received) / sent * 100, 1) if sent > 0 else 100
                        stats["packet_loss"] = f"{loss_percent}%"
                    except:
                        pass
                # Linux格式：4 packets transmitted, 4 received, 0% packet loss
                elif "packets transmitted" in line_lower:
                    try:
                        parts = line.split(',')
                        sent = int(parts[0].split()[0])
                        received = int(parts[1].split()[0])
                        stats["packets_sent"] = sent
                        stats["packets_received"] = received
                        stats["packet_loss"] = parts[2].strip().split()[0]
                    except:
                        pass
                # Windows中文时间信息：最短 = 0ms，最长 = 0ms，平均 = 0ms
                elif "最短" in line and "最长" in line and "平均" in line:
                    try:
                        # 解析格式：最短 = 0ms，最长 = 0ms，平均 = 0ms
                        parts = line.split('，')
                        min_time = parts[0].split('=')[1].strip()
                        max_time = parts[1].split('=')[1].strip()
                        avg_time = parts[2].split('=')[1].strip()
                        stats["min_time"] = min_time
                        stats["max_time"] = max_time
                        stats["avg_time"] = avg_time
                    except:
                        pass
                # Windows英文时间信息：Minimum = 0ms, Maximum = 1ms, Average = 0ms
                elif "minimum" in line_lower and "maximum" in line_lower and "average" in line_lower:
                    try:
                        parts = line.split(',')
                        min_time = [p for p in parts if 'minimum' in p.lower()][0].split('=')[1].strip()
                        max_time = [p for p in parts if 'maximum' in p.lower()][0].split('=')[1].strip() 
                        avg_time = [p for p in parts if 'average' in p.lower()][0].split('=')[1].strip()
                        stats["min_time"] = min_time
                        stats["max_time"] = max_time
                        stats["avg_time"] = avg_time
                    except:
                        pass
                # Linux时间信息：min/avg/max/mdev = 12.3/23.4/45.6/7.8 ms
                elif "min/avg/max" in line_lower:
                    try:
                        times = line.split('=')[1].strip().split('/')
                        stats["min_time"] = f"{times[0].strip()}ms"
                        stats["avg_time"] = f"{times[1].strip()}ms"
                        stats["max_time"] = f"{times[2].strip()}ms"
                    except:
                        pass
        
        return {
            "target": target,
            "success": success,
            "timestamp": datetime.now().isoformat(),
            "duration": round(end_time - start_time, 2),
            "statistics": stats,
            "raw_output": output_lines[:10],  # 只返回前10行避免输出过长
            "error_output": error_lines[:5] if error_lines and error_lines[0] else [],
            "system": system,
            "command": " ".join(cmd)
        }
        
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=408,
            detail=f"ping {target} 超时（30秒）"
        )
    except subprocess.SubprocessError as e:
        raise HTTPException(
            status_code=500,
            detail=f"执行ping命令失败: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"ping操作发生错误: {str(e)}"
        )

# ==================================================
# 创建健康检查路由器
# ==================================================

health_router = Router(
    path="/api/health",
    tags=["系统监控"],
    route_handlers=[
        health_check,
        detailed_status,
        ping
    ]
)

# ==================================================
# 导出路由器
# ==================================================

health_routes = [health_router]
