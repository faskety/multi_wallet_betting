"""
钱包管理器模块
负责管理多个钱包实例和API凭证
"""
import logging
import sys
from typing import List, Dict, Optional
sys.path.append(str((Path(__file__).parent.parent.parent / "py-clob-client").absolute()))

from pathlib import Path
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds

from ..config.wallet_config import WalletInfo
from ..utils.logger import log_function_call


logger = logging.getLogger(__name__)


class WalletManager:
    """
    钱包管理器
    管理多个钱包的客户端实例和API凭证
    """
    
    def __init__(
        self,
        host: str,
        chain_id: int,
        wallets: List[WalletInfo],
        api_creds: Optional[Dict[str, ApiCreds]] = None
    ):
        """
        初始化钱包管理器
        
        Args:
            host: Polymarket CLOB API host
            chain_id: 区块链ID
            wallets: 钱包信息列表
            api_creds: API凭证字典，key为钱包地址
        """
        log_function_call(
            logger,
            "WalletManager.__init__",
            host=host,
            chain_id=chain_id,
            wallet_count=len(wallets)
        )
        
        self.host = host
        self.chain_id = chain_id
        self.wallets = wallets
        self.api_creds = api_creds or {}
        
        # 客户端缓存
        self._clients: Dict[str, ClobClient] = {}
        
        logger.info(
            f"WalletManager initialized with {len(wallets)} wallets, "
            f"{len(self.api_creds)} API credentials"
        )
    
    def get_client(self, wallet: WalletInfo, require_l2_auth: bool = False) -> ClobClient:
        """
        获取指定钱包的客户端实例
        
        Args:
            wallet: 钱包信息
            require_l2_auth: 是否需要L2认证（API凭证）
            
        Returns:
            ClobClient实例
        """
        logger.debug(f"Getting client for wallet: {wallet.address}")
        
        # 检查缓存
        if wallet.address in self._clients:
            logger.debug(f"Returning cached client for {wallet.address}")
            return self._clients[wallet.address]
        
        # 获取API凭证
        creds = None
        if require_l2_auth:
            creds = self.api_creds.get(wallet.address)
            if not creds:
                logger.warning(
                    f"L2 auth required but no API credentials found for {wallet.address}"
                )
                raise ValueError(
                    f"No API credentials for wallet {wallet.address}. "
                    "L2 authentication required."
                )
            logger.debug(f"Using API credentials for wallet {wallet.address}")
        
        # 创建客户端
        logger.info(f"Creating new client for wallet {wallet.address}")
        
        try:
            # 确保私钥格式正确
            private_key = wallet.private_key
            if private_key.startswith('0x'):
                private_key = private_key[2:]
            
            client = ClobClient(
                host=self.host,
                chain_id=self.chain_id,
                key=private_key,
                creds=creds
            )
            
            # 缓存客户端
            self._clients[wallet.address] = client
            
            logger.info(
                f"Client created successfully for {wallet.address}, "
                f"mode: {'L2' if creds else 'L1'}"
            )
            
            return client
            
        except Exception as e:
            logger.error(
                f"Failed to create client for wallet {wallet.address}: {e}",
                exc_info=True
            )
            raise
    
    def get_all_clients(
        self,
        require_l2_auth: bool = False
    ) -> Dict[str, ClobClient]:
        """
        获取所有钱包的客户端实例
        
        Args:
            require_l2_auth: 是否需要L2认证
            
        Returns:
            地址到客户端的映射
        """
        logger.info(f"Getting clients for all {len(self.wallets)} wallets")
        
        clients = {}
        successful = 0
        failed = 0
        
        for wallet in self.wallets:
            try:
                client = self.get_client(wallet, require_l2_auth)
                clients[wallet.address] = client
                successful += 1
            except Exception as e:
                logger.error(
                    f"Failed to get client for wallet {wallet.address}: {e}"
                )
                failed += 1
                continue
        
        logger.info(
            f"Client retrieval complete: {successful} successful, {failed} failed"
        )
        
        return clients
    
    def set_api_credentials(self, address: str, creds: ApiCreds):
        """
        设置钱包的API凭证
        
        Args:
            address: 钱包地址
            creds: API凭证
        """
        logger.info(f"Setting API credentials for wallet {address}")
        
        self.api_creds[address] = creds
        
        # 清除该钱包的客户端缓存，以便下次使用新凭证
        if address in self._clients:
            logger.debug(f"Clearing cached client for {address}")
            del self._clients[address]
        
        logger.info(f"API credentials set for {address}")
    
    def get_wallet_by_address(self, address: str) -> Optional[WalletInfo]:
        """
        根据地址获取钱包信息
        
        Args:
            address: 钱包地址
            
        Returns:
            钱包信息，未找到返回None
        """
        logger.debug(f"Searching for wallet: {address}")
        
        for wallet in self.wallets:
            if wallet.address.lower() == address.lower():
                logger.debug(f"Wallet found: {address}")
                return wallet
        
        logger.warning(f"Wallet not found: {address}")
        return None
    
    def get_all_addresses(self) -> List[str]:
        """
        获取所有钱包地址
        
        Returns:
            地址列表
        """
        addresses = [w.address for w in self.wallets]
        logger.debug(f"Retrieved {len(addresses)} wallet addresses")
        return addresses
    
    def get_wallet_count(self) -> int:
        """
        获取钱包数量
        
        Returns:
            钱包数量
        """
        count = len(self.wallets)
        logger.debug(f"Total wallet count: {count}")
        return count
    
    def clear_client_cache(self):
        """清除所有客户端缓存"""
        logger.info("Clearing all client cache")
        old_count = len(self._clients)
        self._clients.clear()
        logger.info(f"Cleared {old_count} cached clients")
    
    def has_api_credentials(self, address: str) -> bool:
        """
        检查钱包是否有API凭证
        
        Args:
            address: 钱包地址
            
        Returns:
            是否有凭证
        """
        has_creds = address in self.api_creds
        logger.debug(f"Wallet {address} has API credentials: {has_creds}")
        return has_creds
