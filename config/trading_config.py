"""
交易配置模块
管理交易相关的配置参数
"""
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import yaml
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class PolymarketConfig:
    """Polymarket平台配置"""
    host: str = "https://clob.polymarket.com"
    chain_id: int = 137  # Polygon mainnet
    
    def __post_init__(self):
        logger.debug(f"PolymarketConfig: host={self.host}, chain_id={self.chain_id}")


@dataclass
class OrderConfig:
    """订单配置"""
    default_expiration: int = 0  # 0表示不过期
    default_fee_rate_bps: int = 0  # 基点费率
    min_order_size: float = 0.1  # 最小订单大小
    max_slippage: float = 0.05  # 最大滑点 5%
    
    def __post_init__(self):
        logger.debug(
            f"OrderConfig: expiration={self.default_expiration}, "
            f"fee_rate={self.default_fee_rate_bps}, "
            f"min_size={self.min_order_size}, "
            f"max_slippage={self.max_slippage}"
        )


@dataclass
class ExecutionConfig:
    """执行配置"""
    max_retries: int = 3  # 最大重试次数
    retry_delay: float = 1.0  # 重试延迟（秒）
    batch_size: int = 5  # 批量执行大小
    concurrent_limit: int = 10  # 并发限制
    order_interval: float = 0.5  # 订单间隔（秒）
    
    def __post_init__(self):
        logger.debug(
            f"ExecutionConfig: retries={self.max_retries}, "
            f"retry_delay={self.retry_delay}, batch={self.batch_size}, "
            f"concurrent={self.concurrent_limit}, interval={self.order_interval}"
        )


@dataclass
class StrategyConfig:
    """策略配置"""
    enable_random_allocation: bool = True  # 启用随机分配
    min_wallet_allocation: float = 0.0  # 每个钱包最小分配
    price_randomization: float = 0.0  # 价格随机化范围
    size_randomization: float = 0.1  # 大小随机化范围（10%）
    
    def __post_init__(self):
        logger.debug(
            f"StrategyConfig: random_allocation={self.enable_random_allocation}, "
            f"min_allocation={self.min_wallet_allocation}, "
            f"price_rand={self.price_randomization}, "
            f"size_rand={self.size_randomization}"
        )


class TradingConfig:
    """
    交易配置管理器
    统一管理所有交易相关配置
    """
    
    def __init__(
        self,
        polymarket_config: Optional[PolymarketConfig] = None,
        order_config: Optional[OrderConfig] = None,
        execution_config: Optional[ExecutionConfig] = None,
        strategy_config: Optional[StrategyConfig] = None
    ):
        """
        初始化交易配置
        
        Args:
            polymarket_config: Polymarket配置
            order_config: 订单配置
            execution_config: 执行配置
            strategy_config: 策略配置
        """
        logger.info("Initializing TradingConfig")
        
        self.polymarket = polymarket_config or PolymarketConfig()
        self.order = order_config or OrderConfig()
        self.execution = execution_config or ExecutionConfig()
        self.strategy = strategy_config or StrategyConfig()
        
        logger.info("TradingConfig initialized with default/provided settings")
    
    @classmethod
    def from_yaml(cls, config_path: str) -> 'TradingConfig':
        """
        从YAML文件加载配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            TradingConfig实例
        """
        logger.info(f"Loading trading config from: {config_path}")
        
        try:
            config_file = Path(config_path)
            
            if not config_file.exists():
                logger.error(f"Config file not found: {config_path}")
                raise FileNotFoundError(f"Config file not found: {config_path}")
            
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            logger.debug(f"Config data loaded: {config_data.keys() if config_data else 'empty'}")
            
            # 解析各部分配置
            polymarket_data = config_data.get('polymarket', {})
            order_data = config_data.get('order', {})
            execution_data = config_data.get('execution', {})
            strategy_data = config_data.get('strategy', {})
            
            logger.debug("Parsing config sections")
            
            return cls(
                polymarket_config=PolymarketConfig(**polymarket_data) if polymarket_data else None,
                order_config=OrderConfig(**order_data) if order_data else None,
                execution_config=ExecutionConfig(**execution_data) if execution_data else None,
                strategy_config=StrategyConfig(**strategy_data) if strategy_data else None
            )
            
        except Exception as e:
            logger.error(f"Failed to load config from {config_path}: {e}", exc_info=True)
            raise
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            配置字典
        """
        logger.debug("Converting TradingConfig to dictionary")
        
        return {
            'polymarket': {
                'host': self.polymarket.host,
                'chain_id': self.polymarket.chain_id
            },
            'order': {
                'default_expiration': self.order.default_expiration,
                'default_fee_rate_bps': self.order.default_fee_rate_bps,
                'min_order_size': self.order.min_order_size,
                'max_slippage': self.order.max_slippage
            },
            'execution': {
                'max_retries': self.execution.max_retries,
                'retry_delay': self.execution.retry_delay,
                'batch_size': self.execution.batch_size,
                'concurrent_limit': self.execution.concurrent_limit,
                'order_interval': self.execution.order_interval
            },
            'strategy': {
                'enable_random_allocation': self.strategy.enable_random_allocation,
                'min_wallet_allocation': self.strategy.min_wallet_allocation,
                'price_randomization': self.strategy.price_randomization,
                'size_randomization': self.strategy.size_randomization
            }
        }
    
    def save_to_yaml(self, config_path: str):
        """
        保存配置到YAML文件
        
        Args:
            config_path: 配置文件路径
        """
        logger.info(f"Saving trading config to: {config_path}")
        
        try:
            config_file = Path(config_path)
            config_file.parent.mkdir(parents=True, exist_ok=True)
            
            config_dict = self.to_dict()
            
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.safe_dump(config_dict, f, default_flow_style=False, sort_keys=False)
            
            logger.info(f"Config saved successfully to {config_path}")
            
        except Exception as e:
            logger.error(f"Failed to save config to {config_path}: {e}", exc_info=True)
            raise
    
    def validate(self) -> bool:
        """
        验证配置有效性
        
        Returns:
            配置是否有效
        """
        logger.info("Validating trading configuration")
        
        is_valid = True
        
        # 验证Polymarket配置
        if not self.polymarket.host:
            logger.error("Polymarket host is empty")
            is_valid = False
        
        if self.polymarket.chain_id not in [137, 80002]:  # Polygon mainnet or Amoy testnet
            logger.warning(f"Unusual chain_id: {self.polymarket.chain_id}")
        
        # 验证订单配置
        if self.order.min_order_size <= 0:
            logger.error(f"Invalid min_order_size: {self.order.min_order_size}")
            is_valid = False
        
        if self.order.max_slippage < 0 or self.order.max_slippage > 1:
            logger.error(f"Invalid max_slippage: {self.order.max_slippage}")
            is_valid = False
        
        # 验证执行配置
        if self.execution.max_retries < 0:
            logger.error(f"Invalid max_retries: {self.execution.max_retries}")
            is_valid = False
        
        if self.execution.batch_size <= 0:
            logger.error(f"Invalid batch_size: {self.execution.batch_size}")
            is_valid = False
        
        if is_valid:
            logger.info("Configuration validation passed")
        else:
            logger.error("Configuration validation failed")
        
        return is_valid
