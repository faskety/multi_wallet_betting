"""
统一配置加载器
从单个YAML文件加载所有配置（包括钱包、交易、策略等）
"""
import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import yaml
from pathlib import Path

from .wallet_config import WalletConfig
from .trading_config import TradingConfig
from py_clob_client.clob_types import ApiCreds


logger = logging.getLogger(__name__)


@dataclass
class WalletConfigData:
    """钱包配置数据"""
    # 助记词配置
    mnemonic_enabled: bool = False
    mnemonic_phrase: str = ""
    derive_count: int = 5
    start_index: int = 0
    
    # 私钥配置
    private_keys_enabled: bool = False
    private_keys: List[str] = field(default_factory=list)
    
    # API凭证配置
    default_api_credentials_enabled: bool = False
    default_api_key: str = ""
    default_api_secret: str = ""
    default_api_passphrase: str = ""
    
    # 特定钱包的API凭证
    wallet_specific_credentials: List[Dict[str, str]] = field(default_factory=list)


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    console_output: bool = True
    file_output: bool = True
    log_dir: str = "logs"


class ConfigLoader:
    """
    统一配置加载器
    从单个YAML文件加载所有系统配置
    """
    
    @staticmethod
    def load_from_yaml(config_path: str) -> Dict[str, Any]:
        """
        从YAML文件加载完整配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            包含所有配置的字典
        """
        logger.info(f"从YAML文件加载配置: {config_path}")
        
        config_file = Path(config_path)
        
        if not config_file.exists():
            logger.error(f"配置文件不存在: {config_path}")
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            if not config_data:
                logger.error("配置文件为空")
                raise ValueError("Empty config file")
            
            logger.info("配置文件加载成功")
            logger.debug(f"配置键: {list(config_data.keys())}")
            
            return config_data
            
        except yaml.YAMLError as e:
            logger.error(f"YAML解析错误: {e}", exc_info=True)
            raise ValueError(f"Invalid YAML format: {e}")
        except Exception as e:
            logger.error(f"加载配置失败: {e}", exc_info=True)
            raise
    
    @staticmethod
    def load_wallet_config(config_path: str) -> WalletConfig:
        """
        从YAML加载钱包配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            WalletConfig实例
        """
        logger.info("加载钱包配置")
        
        config_data = ConfigLoader.load_from_yaml(config_path)
        wallet_config = WalletConfig()
        
        wallet_section = config_data.get('wallet', {})
        
        # 加载助记词配置
        mnemonic_config = wallet_section.get('mnemonic', {})
        if mnemonic_config.get('enabled', False):
            phrase = mnemonic_config.get('phrase', '')
            
            if phrase:
                logger.info("使用配置文件中的助记词")
                wallet_config.set_mnemonic(phrase)
                
                derive_count = mnemonic_config.get('derive_count', 5)
                start_index = mnemonic_config.get('start_index', 0)
                
                wallet_config.derive_wallets_from_mnemonic(
                    count=derive_count,
                    start_index=start_index
                )
                
                logger.info(f"从助记词派生了 {derive_count} 个钱包")
            else:
                logger.warning("助记词已启用但未提供phrase")
        
        # 加载私钥配置
        private_keys_config = wallet_section.get('private_keys', {})
        if private_keys_config.get('enabled', False):
            keys = private_keys_config.get('keys', [])
            
            if keys:
                logger.info(f"从配置文件加载 {len(keys)} 个私钥")
                wallet_config.add_private_keys(keys)
            else:
                logger.warning("私钥已启用但未提供keys列表")
        
        # 检查是否有钱包
        if wallet_config.get_wallet_count() == 0:
            logger.warning("未配置任何钱包（助记词和私钥都未启用或为空）")
        
        logger.info(f"钱包配置加载完成，共 {wallet_config.get_wallet_count()} 个钱包")
        
        return wallet_config
    
    @staticmethod
    def load_api_credentials(config_path: str) -> Dict[str, ApiCreds]:
        """
        从YAML加载API凭证
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            钱包地址到API凭证的映射
        """
        logger.info("加载API凭证配置")
        
        config_data = ConfigLoader.load_from_yaml(config_path)
        wallet_section = config_data.get('wallet', {})
        credentials_map = {}
        
        # 加载默认API凭证
        default_creds_config = wallet_section.get('default_api_credentials', {})
        default_creds = None
        
        if default_creds_config.get('enabled', False):
            api_key = default_creds_config.get('api_key', '')
            api_secret = default_creds_config.get('api_secret', '')
            api_passphrase = default_creds_config.get('api_passphrase', '')
            
            if api_key and api_secret and api_passphrase:
                default_creds = ApiCreds(
                    api_key=api_key,
                    api_secret=api_secret,
                    api_passphrase=api_passphrase
                )
                logger.info("默认API凭证已配置")
            else:
                logger.warning("默认API凭证已启用但信息不完整")
        
        # 加载特定钱包的API凭证
        specific_creds = wallet_section.get('wallet_specific_credentials', [])
        
        for cred_config in specific_creds:
            address = cred_config.get('address', '')
            api_key = cred_config.get('api_key', '')
            api_secret = cred_config.get('api_secret', '')
            api_passphrase = cred_config.get('api_passphrase', '')
            
            if address and api_key and api_secret and api_passphrase:
                credentials_map[address] = ApiCreds(
                    api_key=api_key,
                    api_secret=api_secret,
                    api_passphrase=api_passphrase
                )
                logger.debug(f"为钱包 {address[:10]}... 配置了专用API凭证")
            else:
                logger.warning(f"钱包专用凭证配置不完整: {address}")
        
        logger.info(
            f"API凭证加载完成: 默认={'已配置' if default_creds else '未配置'}, "
            f"专用凭证={len(credentials_map)}个"
        )
        
        return {
            'default': default_creds,
            'specific': credentials_map
        }
    
    @staticmethod
    def load_trading_config(config_path: str) -> TradingConfig:
        """
        从YAML加载交易配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            TradingConfig实例
        """
        logger.info("加载交易配置")
        
        # 使用TradingConfig的from_yaml方法
        trading_config = TradingConfig.from_yaml(config_path)
        
        logger.info("交易配置加载完成")
        
        return trading_config
    
    @staticmethod
    def load_logging_config(config_path: str) -> LoggingConfig:
        """
        从YAML加载日志配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            LoggingConfig实例
        """
        logger.info("加载日志配置")
        
        config_data = ConfigLoader.load_from_yaml(config_path)
        logging_section = config_data.get('logging', {})
        
        logging_config = LoggingConfig(
            level=logging_section.get('level', 'INFO'),
            console_output=logging_section.get('console_output', True),
            file_output=logging_section.get('file_output', True),
            log_dir=logging_section.get('log_dir', 'logs')
        )
        
        logger.info(f"日志配置: level={logging_config.level}, dir={logging_config.log_dir}")
        
        return logging_config
    
    @staticmethod
    def load_all_configs(config_path: str) -> Dict[str, Any]:
        """
        加载所有配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            包含所有配置对象的字典
        """
        logger.info("=" * 60)
        logger.info(f"开始加载完整配置: {config_path}")
        logger.info("=" * 60)
        
        try:
            wallet_config = ConfigLoader.load_wallet_config(config_path)
            api_credentials = ConfigLoader.load_api_credentials(config_path)
            trading_config = ConfigLoader.load_trading_config(config_path)
            logging_config = ConfigLoader.load_logging_config(config_path)
            
            logger.info("=" * 60)
            logger.info("所有配置加载完成")
            logger.info(f"  钱包数量: {wallet_config.get_wallet_count()}")
            logger.info(f"  交易配置: {trading_config.polymarket.host}")
            logger.info(f"  日志级别: {logging_config.level}")
            logger.info("=" * 60)
            
            return {
                'wallet_config': wallet_config,
                'api_credentials': api_credentials,
                'trading_config': trading_config,
                'logging_config': logging_config
            }
            
        except Exception as e:
            logger.error(f"配置加载失败: {e}", exc_info=True)
            raise
