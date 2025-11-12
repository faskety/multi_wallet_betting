"""
钱包配置管理模块
支持助记词和私钥列表的管理
"""
import logging
from typing import List, Optional
from dataclasses import dataclass
from eth_account import Account
from eth_account.hdaccount import generate_mnemonic, seed_from_mnemonic, key_from_seed


logger = logging.getLogger(__name__)


@dataclass
class WalletInfo:
    """钱包信息数据类"""
    address: str
    private_key: str
    index: Optional[int] = None  # 如果从助记词派生则有索引
    
    def __post_init__(self):
        logger.debug(f"WalletInfo created: address={self.address[:10]}..., index={self.index}")


class WalletConfig:
    """
    钱包配置管理器
    支持从助记词派生和直接导入私钥
    """
    
    def __init__(self):
        """初始化钱包配置管理器"""
        self.wallets: List[WalletInfo] = []
        self.mnemonic: Optional[str] = None
        logger.info("WalletConfig initialized")
    
    def set_mnemonic(self, mnemonic: str):
        """
        设置助记词
        
        Args:
            mnemonic: 助记词字符串
        """
        logger.info("Setting mnemonic for wallet derivation")
        self.mnemonic = mnemonic
        logger.debug(f"Mnemonic set (length: {len(mnemonic.split())} words)")
    
    def generate_mnemonic(self, strength: int = 128) -> str:
        """
        生成新的助记词
        
        Args:
            strength: 助记词强度 (128=12词, 256=24词)
            
        Returns:
            生成的助记词
        """
        logger.info(f"Generating new mnemonic with strength {strength}")
        
        try:
            mnemonic = generate_mnemonic(strength=strength)
            self.mnemonic = mnemonic
            logger.info(f"Mnemonic generated ({len(mnemonic.split())} words)")
            return mnemonic
        except Exception as e:
            logger.error(f"Failed to generate mnemonic: {e}", exc_info=True)
            raise
    
    def derive_wallets_from_mnemonic(
        self,
        count: int,
        start_index: int = 0,
        path_prefix: str = "m/44'/60'/0'/0/"
    ) -> List[WalletInfo]:
        """
        从助记词派生多个钱包
        
        Args:
            count: 要派生的钱包数量
            start_index: 起始索引
            path_prefix: HD路径前缀
            
        Returns:
            钱包信息列表
        """
        logger.info(
            f"Deriving {count} wallets from mnemonic, "
            f"start_index={start_index}, path_prefix={path_prefix}"
        )
        
        if not self.mnemonic:
            logger.error("No mnemonic set for wallet derivation")
            raise ValueError("Mnemonic not set. Call set_mnemonic() first.")
        
        derived_wallets = []
        
        try:
            # 从助记词生成种子
            seed = seed_from_mnemonic(self.mnemonic, "")
            logger.debug(f"Seed generated from mnemonic")
            
            for i in range(count):
                index = start_index + i
                path = f"{path_prefix}{index}"
                
                logger.debug(f"Deriving wallet at path: {path}")
                
                # 从种子和路径派生私钥
                private_key_bytes = key_from_seed(seed, path)
                private_key = private_key_bytes.hex()
                
                # 从私钥创建账户
                account = Account.from_key(private_key)
                
                wallet_info = WalletInfo(
                    address=account.address,
                    private_key=private_key,
                    index=index
                )
                
                derived_wallets.append(wallet_info)
                self.wallets.append(wallet_info)
                
                logger.info(
                    f"Wallet derived: index={index}, address={wallet_info.address}"
                )
            
            logger.info(f"Successfully derived {count} wallets")
            return derived_wallets
            
        except Exception as e:
            logger.error(f"Failed to derive wallets: {e}", exc_info=True)
            raise
    
    def add_private_key(self, private_key: str) -> WalletInfo:
        """
        添加单个私钥
        
        Args:
            private_key: 十六进制私钥字符串
            
        Returns:
            钱包信息
        """
        logger.info("Adding wallet from private key")
        
        try:
            # 确保私钥格式正确
            if private_key.startswith('0x'):
                private_key = private_key[2:]
            
            logger.debug(f"Private key length: {len(private_key)} chars")
            
            # 从私钥创建账户
            account = Account.from_key(private_key)
            
            wallet_info = WalletInfo(
                address=account.address,
                private_key=private_key,
                index=None
            )
            
            self.wallets.append(wallet_info)
            logger.info(f"Wallet added: address={wallet_info.address}")
            
            return wallet_info
            
        except Exception as e:
            logger.error(f"Failed to add private key: {e}", exc_info=True)
            raise
    
    def add_private_keys(self, private_keys: List[str]) -> List[WalletInfo]:
        """
        批量添加私钥
        
        Args:
            private_keys: 私钥列表
            
        Returns:
            钱包信息列表
        """
        logger.info(f"Adding {len(private_keys)} wallets from private keys")
        
        added_wallets = []
        
        for idx, private_key in enumerate(private_keys):
            try:
                logger.debug(f"Processing private key {idx + 1}/{len(private_keys)}")
                wallet_info = self.add_private_key(private_key)
                added_wallets.append(wallet_info)
            except Exception as e:
                logger.error(
                    f"Failed to add private key {idx + 1}: {e}",
                    exc_info=True
                )
                # 继续处理其他私钥
                continue
        
        logger.info(f"Successfully added {len(added_wallets)}/{len(private_keys)} wallets")
        return added_wallets
    
    def get_all_wallets(self) -> List[WalletInfo]:
        """
        获取所有钱包
        
        Returns:
            钱包信息列表
        """
        logger.debug(f"Retrieving all wallets: {len(self.wallets)} total")
        return self.wallets.copy()
    
    def get_wallet_by_address(self, address: str) -> Optional[WalletInfo]:
        """
        根据地址获取钱包
        
        Args:
            address: 钱包地址
            
        Returns:
            钱包信息，如果未找到则返回None
        """
        logger.debug(f"Searching for wallet with address: {address}")
        
        for wallet in self.wallets:
            if wallet.address.lower() == address.lower():
                logger.debug(f"Wallet found for address: {address}")
                return wallet
        
        logger.warning(f"Wallet not found for address: {address}")
        return None
    
    def get_wallet_count(self) -> int:
        """
        获取钱包数量
        
        Returns:
            钱包数量
        """
        count = len(self.wallets)
        logger.debug(f"Total wallet count: {count}")
        return count
    
    def clear_wallets(self):
        """清空所有钱包"""
        logger.warning("Clearing all wallets")
        old_count = len(self.wallets)
        self.wallets.clear()
        logger.info(f"Cleared {old_count} wallets")
    
    def get_addresses(self) -> List[str]:
        """
        获取所有钱包地址
        
        Returns:
            地址列表
        """
        addresses = [wallet.address for wallet in self.wallets]
        logger.debug(f"Retrieved {len(addresses)} wallet addresses")
        return addresses
