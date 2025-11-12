"""
持仓监控模块
监控多钱包的余额、持仓和盈亏
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from ..core.wallet_manager import WalletManager
from ..core.market_client import MarketClient
from ..utils.logger import log_function_call, log_balance_info
from ..utils.helpers import safe_float_conversion


logger = logging.getLogger(__name__)


@dataclass
class WalletBalance:
    """钱包余额信息"""
    address: str
    collateral_balance: float
    collateral_allowance: float
    conditional_balances: Dict[str, float]  # token_id -> balance
    
    def __post_init__(self):
        logger.debug(
            f"WalletBalance created: {self.address[:10]}..., "
            f"collateral={self.collateral_balance}"
        )


@dataclass
class PositionSummary:
    """持仓汇总"""
    token_id: str
    total_balance: float
    wallet_count: int
    wallet_balances: Dict[str, float]  # address -> balance
    
    def __post_init__(self):
        logger.debug(
            f"PositionSummary: token={self.token_id[:12]}..., "
            f"total={self.total_balance}, wallets={self.wallet_count}"
        )


class PortfolioMonitor:
    """
    持仓监控器
    监控多钱包的余额和持仓情况
    """
    
    def __init__(self, wallet_manager: WalletManager):
        """
        初始化持仓监控器
        
        Args:
            wallet_manager: 钱包管理器
        """
        log_function_call(logger, "PortfolioMonitor.__init__")
        
        self.wallet_manager = wallet_manager
        logger.info("PortfolioMonitor initialized")
    
    def get_wallet_balance(
        self,
        wallet_address: str,
        token_ids: Optional[List[str]] = None
    ) -> Optional[WalletBalance]:
        """
        获取单个钱包的余额信息
        
        Args:
            wallet_address: 钱包地址
            token_ids: 要查询的token ID列表（可选）
            
        Returns:
            钱包余额信息，失败返回None
        """
        logger.info(f"Getting balance for wallet: {wallet_address[:10]}...")
        
        try:
            # 获取钱包
            wallet = self.wallet_manager.get_wallet_by_address(wallet_address)
            if not wallet:
                logger.error(f"Wallet not found: {wallet_address}")
                return None
            
            # 获取客户端
            client = self.wallet_manager.get_client(wallet, require_l2_auth=True)
            market_client = MarketClient(client)
            
            # 查询collateral余额
            logger.debug("Querying collateral balance")
            collateral_data = market_client.get_balance()
            
            if not collateral_data:
                logger.warning(f"Failed to get collateral balance for {wallet_address}")
                return None
            
            collateral_balance = collateral_data.get("balance", 0.0)
            collateral_allowance = collateral_data.get("allowance", 0.0)
            
            log_balance_info(
                logger,
                wallet_address=wallet_address,
                asset_type="COLLATERAL",
                balance=collateral_balance,
                allowance=collateral_allowance
            )
            
            # 查询conditional token余额
            conditional_balances = {}
            
            if token_ids:
                logger.debug(f"Querying {len(token_ids)} conditional token balances")
                
                for token_id in token_ids:
                    from py_clob_client.clob_types import AssetType
                    
                    token_data = market_client.get_balance(
                        asset_type=AssetType.CONDITIONAL,
                        token_id=token_id
                    )
                    
                    if token_data:
                        balance = token_data.get("balance", 0.0)
                        conditional_balances[token_id] = balance
                        
                        log_balance_info(
                            logger,
                            wallet_address=wallet_address,
                            asset_type=f"TOKEN_{token_id[:12]}",
                            balance=balance
                        )
            
            wallet_balance = WalletBalance(
                address=wallet_address,
                collateral_balance=collateral_balance,
                collateral_allowance=collateral_allowance,
                conditional_balances=conditional_balances
            )
            
            logger.info(f"Balance retrieved for {wallet_address[:10]}...")
            return wallet_balance
            
        except Exception as e:
            logger.error(
                f"Failed to get wallet balance for {wallet_address}: {e}",
                exc_info=True
            )
            return None
    
    def get_all_balances(
        self,
        token_ids: Optional[List[str]] = None
    ) -> List[WalletBalance]:
        """
        获取所有钱包的余额
        
        Args:
            token_ids: 要查询的token ID列表（可选）
            
        Returns:
            钱包余额列表
        """
        logger.info(f"Getting balances for all {self.wallet_manager.get_wallet_count()} wallets")
        
        balances = []
        addresses = self.wallet_manager.get_all_addresses()
        
        for idx, address in enumerate(addresses):
            logger.info(f"Processing wallet {idx + 1}/{len(addresses)}")
            
            balance = self.get_wallet_balance(address, token_ids)
            
            if balance:
                balances.append(balance)
            else:
                logger.warning(f"Failed to get balance for wallet {address}")
        
        logger.info(f"Retrieved balances for {len(balances)}/{len(addresses)} wallets")
        
        return balances
    
    def get_position_summary(
        self,
        token_id: str
    ) -> Optional[PositionSummary]:
        """
        获取特定token的持仓汇总
        
        Args:
            token_id: Token ID
            
        Returns:
            持仓汇总，失败返回None
        """
        logger.info(f"Getting position summary for token: {token_id[:12]}...")
        
        try:
            wallet_balances = {}
            total_balance = 0.0
            
            addresses = self.wallet_manager.get_all_addresses()
            
            for address in addresses:
                balance_info = self.get_wallet_balance(address, [token_id])
                
                if balance_info and token_id in balance_info.conditional_balances:
                    balance = balance_info.conditional_balances[token_id]
                    wallet_balances[address] = balance
                    total_balance += balance
                    logger.debug(f"Wallet {address[:10]}... has balance: {balance}")
            
            summary = PositionSummary(
                token_id=token_id,
                total_balance=total_balance,
                wallet_count=len(wallet_balances),
                wallet_balances=wallet_balances
            )
            
            logger.info(
                f"Position summary: {len(wallet_balances)} wallets, "
                f"total balance: {total_balance}"
            )
            
            return summary
            
        except Exception as e:
            logger.error(
                f"Failed to get position summary for {token_id}: {e}",
                exc_info=True
            )
            return None
    
    def get_total_collateral(self) -> float:
        """
        获取所有钱包的总collateral余额
        
        Returns:
            总余额
        """
        logger.info("Calculating total collateral across all wallets")
        
        total = 0.0
        balances = self.get_all_balances()
        
        for balance in balances:
            total += balance.collateral_balance
            logger.debug(
                f"Wallet {balance.address[:10]}... collateral: "
                f"{balance.collateral_balance}"
            )
        
        logger.info(f"Total collateral: {total}")
        
        return total
    
    def get_open_orders_summary(
        self,
        token_id: Optional[str] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取所有钱包的挂单汇总
        
        Args:
            token_id: Token ID（可选，用于过滤）
            
        Returns:
            地址到订单列表的映射
        """
        logger.info("Getting open orders summary for all wallets")
        
        orders_by_wallet = {}
        addresses = self.wallet_manager.get_all_addresses()
        
        for idx, address in enumerate(addresses):
            logger.info(f"Querying orders for wallet {idx + 1}/{len(addresses)}")
            
            try:
                wallet = self.wallet_manager.get_wallet_by_address(address)
                if not wallet:
                    continue
                
                client = self.wallet_manager.get_client(wallet, require_l2_auth=True)
                market_client = MarketClient(client)
                
                orders = market_client.get_open_orders(asset_id=token_id)
                
                if orders:
                    orders_by_wallet[address] = orders
                    logger.info(f"Wallet {address[:10]}... has {len(orders)} open orders")
                else:
                    logger.debug(f"Wallet {address[:10]}... has no open orders")
                    
            except Exception as e:
                logger.error(
                    f"Failed to get orders for wallet {address}: {e}",
                    exc_info=True
                )
                continue
        
        total_orders = sum(len(orders) for orders in orders_by_wallet.values())
        logger.info(
            f"Open orders summary: {total_orders} orders across "
            f"{len(orders_by_wallet)} wallets"
        )
        
        return orders_by_wallet
    
    def calculate_pnl(
        self,
        token_id: str,
        current_price: float,
        initial_cost: float
    ) -> Dict[str, float]:
        """
        计算盈亏
        
        Args:
            token_id: Token ID
            current_price: 当前价格
            initial_cost: 初始成本
            
        Returns:
            盈亏信息字典
        """
        logger.info(
            f"Calculating PnL for token {token_id[:12]}..., "
            f"current_price={current_price}, initial_cost={initial_cost}"
        )
        
        summary = self.get_position_summary(token_id)
        
        if not summary:
            logger.error("Failed to get position summary for PnL calculation")
            return {
                "total_balance": 0.0,
                "current_value": 0.0,
                "initial_cost": initial_cost,
                "pnl": -initial_cost,
                "pnl_percentage": -100.0
            }
        
        current_value = summary.total_balance * current_price
        pnl = current_value - initial_cost
        pnl_percentage = (pnl / initial_cost * 100) if initial_cost > 0 else 0.0
        
        pnl_data = {
            "total_balance": summary.total_balance,
            "current_value": current_value,
            "initial_cost": initial_cost,
            "pnl": pnl,
            "pnl_percentage": pnl_percentage
        }
        
        logger.info(
            f"PnL calculated: balance={summary.total_balance}, "
            f"value={current_value}, pnl={pnl} ({pnl_percentage:.2f}%)"
        )
        
        return pnl_data
