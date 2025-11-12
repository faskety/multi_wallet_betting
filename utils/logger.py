"""
日志工具模块
提供统一的日志记录功能，支持控制台和文件输出
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logger(
    name: str,
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_dir: str = "logs"
) -> logging.Logger:
    """
    设置并返回配置好的logger
    
    Args:
        name: logger名称
        log_level: 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_file: 日志文件名，如果为None则使用默认名称
        log_dir: 日志目录
        
    Returns:
        配置好的Logger实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # 避免重复添加handler
    if logger.handlers:
        logger.info(f"Logger '{name}' already configured with {len(logger.handlers)} handlers")
        return logger
    
    # 创建日志目录
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    logger.debug(f"Log directory created/verified: {log_path.absolute()}")
    
    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    logger.debug("Console handler added to logger")
    
    # 文件handler
    if log_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f"{name}_{timestamp}.log"
    
    file_path = log_path / log_file
    file_handler = logging.FileHandler(file_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.info(f"File handler added: {file_path.absolute()}")
    
    logger.info(f"Logger '{name}' initialized with level {log_level}")
    return logger


def log_function_call(logger: logging.Logger, func_name: str, **kwargs):
    """
    记录函数调用的详细信息
    
    Args:
        logger: Logger实例
        func_name: 函数名称
        **kwargs: 函数参数
    """
    logger.debug(f"Calling function: {func_name}")
    if kwargs:
        logger.debug(f"Function parameters: {kwargs}")


def log_state_change(logger: logging.Logger, var_name: str, old_value, new_value):
    """
    记录状态变化
    
    Args:
        logger: Logger实例
        var_name: 变量名
        old_value: 旧值
        new_value: 新值
    """
    logger.info(f"State change: {var_name} | {old_value} -> {new_value}")


def log_api_call(
    logger: logging.Logger,
    method: str,
    endpoint: str,
    request_data: dict = None,
    response_data: dict = None,
    error: Exception = None
):
    """
    记录API调用的完整信息
    
    Args:
        logger: Logger实例
        method: HTTP方法
        endpoint: API端点
        request_data: 请求数据
        response_data: 响应数据
        error: 错误信息
    """
    logger.info(f"API Call: {method} {endpoint}")
    
    if request_data:
        logger.debug(f"Request data: {request_data}")
    
    if response_data:
        logger.debug(f"Response data: {response_data}")
    
    if error:
        logger.error(f"API Error: {error}", exc_info=True)


def log_order_info(
    logger: logging.Logger,
    order_type: str,
    token_id: str,
    price: float,
    size: float,
    side: str,
    wallet_address: str = None
):
    """
    记录订单信息
    
    Args:
        logger: Logger实例
        order_type: 订单类型
        token_id: Token ID
        price: 价格
        size: 数量
        side: 方向 (BUY/SELL)
        wallet_address: 钱包地址
    """
    logger.info(
        f"Order {order_type} | "
        f"Wallet: {wallet_address[:8] if wallet_address else 'N/A'}... | "
        f"Side: {side} | Price: {price} | Size: {size} | "
        f"Token: {token_id[:12]}..."
    )


def log_execution_result(
    logger: logging.Logger,
    success: bool,
    operation: str,
    details: dict = None,
    error: Exception = None
):
    """
    记录执行结果
    
    Args:
        logger: Logger实例
        success: 是否成功
        operation: 操作名称
        details: 详细信息
        error: 错误信息
    """
    if success:
        logger.info(f"✓ {operation} succeeded")
        if details:
            logger.debug(f"Success details: {details}")
    else:
        logger.error(f"✗ {operation} failed")
        if details:
            logger.error(f"Failure details: {details}")
        if error:
            logger.error(f"Error: {error}", exc_info=True)


def log_performance_metric(
    logger: logging.Logger,
    metric_name: str,
    value: float,
    unit: str = "",
    context: dict = None
):
    """
    记录性能指标
    
    Args:
        logger: Logger实例
        metric_name: 指标名称
        value: 指标值
        unit: 单位
        context: 上下文信息
    """
    logger.info(f"Performance | {metric_name}: {value}{unit}")
    if context:
        logger.debug(f"Metric context: {context}")


def log_balance_info(
    logger: logging.Logger,
    wallet_address: str,
    asset_type: str,
    balance: float,
    allowance: float = None
):
    """
    记录余额信息
    
    Args:
        logger: Logger实例
        wallet_address: 钱包地址
        asset_type: 资产类型
        balance: 余额
        allowance: 授权额度
    """
    logger.info(
        f"Balance | Wallet: {wallet_address[:8]}... | "
        f"Asset: {asset_type} | Balance: {balance}"
        + (f" | Allowance: {allowance}" if allowance is not None else "")
    )


def log_market_info(
    logger: logging.Logger,
    market_id: str,
    market_name: str,
    spread: float = None,
    best_bid: float = None,
    best_ask: float = None
):
    """
    记录市场信息
    
    Args:
        logger: Logger实例
        market_id: 市场ID
        market_name: 市场名称
        spread: 价差
        best_bid: 最佳买价
        best_ask: 最佳卖价
    """
    logger.info(f"Market | {market_name} (ID: {market_id[:12]}...)")
    if spread is not None:
        logger.info(f"Market spread: {spread}")
    if best_bid is not None and best_ask is not None:
        logger.info(f"Best bid: {best_bid} | Best ask: {best_ask}")
