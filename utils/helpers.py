"""
辅助工具函数模块
提供通用的辅助功能
"""
import random
import time
from decimal import Decimal, ROUND_DOWN
from typing import List, Any
import logging


logger = logging.getLogger(__name__)


def round_to_tick_size(price: float, tick_size: str) -> float:
    """
    将价格按照tick_size规则向下取整
    
    Args:
        price: 原始价格
        tick_size: 价格精度 (如 "0.1", "0.01", "0.001")
        
    Returns:
        取整后的价格
    """
    logger.debug(f"Rounding price {price} to tick_size {tick_size}")
    
    tick_decimal = Decimal(tick_size)
    price_decimal = Decimal(str(price))
    
    # 向下取整到最接近的tick_size倍数
    rounded = (price_decimal / tick_decimal).quantize(Decimal('1'), rounding=ROUND_DOWN) * tick_decimal
    result = float(rounded)
    
    logger.debug(f"Rounded result: {result}")
    return result


def validate_price(price: float, tick_size: str) -> bool:
    """
    验证价格是否符合tick_size和范围要求
    
    Args:
        price: 价格
        tick_size: 价格精度
        
    Returns:
        是否有效
    """
    logger.debug(f"Validating price {price} with tick_size {tick_size}")
    
    if price <= 0 or price >= 1:
        logger.warning(f"Price {price} out of valid range (0, 1)")
        return False
    
    tick_decimal = Decimal(tick_size)
    price_decimal = Decimal(str(price))
    
    # 检查是否是tick_size的整数倍
    remainder = price_decimal % tick_decimal
    is_valid = remainder == 0
    
    if not is_valid:
        logger.warning(f"Price {price} is not a multiple of tick_size {tick_size}")
    
    logger.debug(f"Price validation result: {is_valid}")
    return is_valid


def calculate_spread(best_bid: float, best_ask: float) -> float:
    """
    计算买卖价差
    
    Args:
        best_bid: 最佳买价
        best_ask: 最佳卖价
        
    Returns:
        价差
    """
    logger.debug(f"Calculating spread: bid={best_bid}, ask={best_ask}")
    
    if best_bid is None or best_ask is None:
        logger.warning("Cannot calculate spread: bid or ask is None")
        return 0.0
    
    spread = best_ask - best_bid
    logger.debug(f"Spread calculated: {spread}")
    return spread


def split_amount_randomly(
    total_amount: float,
    num_parts: int,
    min_per_part: float = 0.0
) -> List[float]:
    """
    将总金额随机拆分为多份
    
    Args:
        total_amount: 总金额
        num_parts: 拆分份数
        min_per_part: 每份最小金额
        
    Returns:
        拆分后的金额列表
    """
    logger.debug(
        f"Splitting amount {total_amount} into {num_parts} parts "
        f"with min {min_per_part} per part"
    )
    
    if num_parts <= 0:
        logger.error(f"Invalid num_parts: {num_parts}")
        raise ValueError("num_parts must be positive")
    
    if total_amount < min_per_part * num_parts:
        logger.error(
            f"Total amount {total_amount} too small for {num_parts} parts "
            f"with min {min_per_part}"
        )
        raise ValueError("Total amount too small for the required minimum per part")
    
    if num_parts == 1:
        logger.debug(f"Single part: returning [{total_amount}]")
        return [total_amount]
    
    # 随机拆分算法
    available = total_amount - (min_per_part * num_parts)
    parts = [min_per_part] * num_parts
    
    logger.debug(f"Base parts: {parts}, available for distribution: {available}")
    
    # 生成随机分割点
    split_points = sorted([random.uniform(0, 1) for _ in range(num_parts - 1)])
    split_points = [0] + split_points + [1]
    
    logger.debug(f"Split points: {split_points}")
    
    # 分配剩余金额
    for i in range(num_parts):
        ratio = split_points[i + 1] - split_points[i]
        parts[i] += available * ratio
    
    logger.info(f"Amount split into {num_parts} parts: {parts}")
    logger.debug(f"Total after split: {sum(parts)}, original: {total_amount}")
    
    return parts


def select_random_items(items: List[Any], count: int) -> List[Any]:
    """
    从列表中随机选择指定数量的元素（不重复）
    
    Args:
        items: 源列表
        count: 选择数量
        
    Returns:
        随机选择的元素列表
    """
    logger.debug(f"Selecting {count} random items from {len(items)} items")
    
    if count > len(items):
        logger.warning(
            f"Requested count {count} exceeds available items {len(items)}, "
            f"returning all items"
        )
        return items.copy()
    
    selected = random.sample(items, count)
    logger.debug(f"Selected {len(selected)} items")
    return selected


def retry_with_backoff(
    func,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions=(Exception,)
):
    """
    带指数退避的重试装饰器函数
    
    Args:
        func: 要执行的函数
        max_retries: 最大重试次数
        initial_delay: 初始延迟（秒）
        backoff_factor: 退避因子
        exceptions: 需要重试的异常类型
        
    Returns:
        函数执行结果
    """
    logger.debug(
        f"Setting up retry with max_retries={max_retries}, "
        f"initial_delay={initial_delay}, backoff_factor={backoff_factor}"
    )
    
    def wrapper(*args, **kwargs):
        delay = initial_delay
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                logger.debug(f"Attempt {attempt + 1}/{max_retries + 1} for {func.__name__}")
                result = func(*args, **kwargs)
                
                if attempt > 0:
                    logger.info(f"Function {func.__name__} succeeded on attempt {attempt + 1}")
                
                return result
                
            except exceptions as e:
                last_exception = e
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}: {e}"
                )
                
                if attempt < max_retries:
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                    delay *= backoff_factor
                else:
                    logger.error(
                        f"All {max_retries + 1} attempts failed for {func.__name__}"
                    )
        
        raise last_exception
    
    return wrapper


def format_token_id(token_id: str, length: int = 12) -> str:
    """
    格式化token_id用于显示
    
    Args:
        token_id: 完整的token_id
        length: 显示的字符长度
        
    Returns:
        格式化后的字符串
    """
    if not token_id:
        return "N/A"
    
    if len(token_id) <= length:
        return token_id
    
    return f"{token_id[:length]}..."


def format_address(address: str, length: int = 8) -> str:
    """
    格式化钱包地址用于显示
    
    Args:
        address: 完整地址
        length: 显示的字符长度
        
    Returns:
        格式化后的字符串
    """
    if not address:
        return "N/A"
    
    if len(address) <= length:
        return address
    
    return f"{address[:length]}..."


def safe_float_conversion(value, default: float = 0.0) -> float:
    """
    安全地将值转换为float
    
    Args:
        value: 要转换的值
        default: 转换失败时的默认值
        
    Returns:
        转换后的float值
    """
    try:
        result = float(value)
        logger.debug(f"Converted {value} to float: {result}")
        return result
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to convert {value} to float: {e}, using default {default}")
        return default
