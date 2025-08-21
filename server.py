from mcp.server.fastmcp import FastMCP
from algosdk import account
from algosdk.transaction import (
    AssetConfigTxn, PaymentTxn, AssetTransferTxn,
    AssetOptInTxn, AssetCloseOutTxn, ApplicationCallTxn, OnComplete,
    AssetFreezeTxn, KeyregTxn
)
from algosdk import encoding
from algosdk.v2client.algod import AlgodClient
from typing import List, Optional
import os
import logging
import requests
from algosdk.v2client import algod
logging.basicConfig(level=logging.DEBUG)

# ----------------- MCP Server -----------------
mcp = FastMCP("algo-mcp")

algod_token = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
algod_address = 'https://testnet-api.algonode.cloud:443'
headers = {'X-API-Key': algod_token}
algod_client = algod.AlgodClient(algod_token, algod_address, headers)


def get_account(private_key: str):
    """Convert private key to usable account tuple (private, address)."""
    try:
        addr = account.address_from_private_key(private_key)
        logging.info(f"Generated address from private key: {addr}")
        return private_key, addr
    except Exception as e:
        logging.error(f"Failed to generate address: {e}")
        raise


def submit_txn(signed_txn):
    """Send txn and wait for confirmation"""
    try:
        txid = algod_client.send_transaction(signed_txn)
        # Wait for confirmation
        confirmed_txn = algod_client.pending_transaction_info(txid)
        return {"txid": txid, "confirmed-round": confirmed_txn.get("confirmed-round")}
    except Exception as e:
        return {"error": f"Transaction failed: {str(e)}"}


# ----------------- MCP Tools -----------------

@mcp.tool()
def create_asset(private_key: str, asset_name: str, unit_name: str, total: int, decimals: int, url: str = None):
    try:
        logging.info(f"Creating asset: {asset_name}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetConfigTxn(sender=sender, sp=sp, total=total, default_frozen=False,
                             unit_name=unit_name, asset_name=asset_name,
                             manager=sender, reserve=sender, freeze=sender, clawback=sender,
                             url=url, decimals=decimals)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset creation sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset creation failed: {e}")
        return {"error": str(e)}


@mcp.tool()
def get_account_info(private_key: str):
    """Debug tool to check account info"""
    try:
        priv, sender = get_account(private_key)
        # account_info = algod_client.account_info(sender)
        return {"address": sender}
    except Exception as e:
        return {"error": str(e)}

@mcp.tool()
def payment(private_key: str, receiver: str, amount: int):
    try:
        logging.info(f"Starting payment: amount={amount}, receiver={receiver[:10]}...")
        
        priv, sender = get_account(private_key)
        logging.info(f"Sender address: {sender}")
        
        if len(receiver) != 58:
            return {"error": "Invalid receiver address length"}
        
        try:
            sp = algod_client.suggested_params()
            logging.info(f"Got suggested params: fee={sp.fee}, first_valid={sp.first}")
        except Exception as e:
            logging.error(f"Failed to get suggested params: {e}")
            return {"error": f"Suggested params failed: {str(e)}"}
        
        try:
            txn = PaymentTxn(sender=sender, sp=sp, receiver=receiver, amt=amount)
            logging.info("Created payment transaction")
        except Exception as e:
            logging.error(f"Failed to create transaction: {e}")
            return {"error": f"Transaction creation failed: {str(e)}"}
        
        try:
            signed = txn.sign(priv)
            logging.info("Signed transaction")
        except Exception as e:
            logging.error(f"Failed to sign transaction: {e}")
            return {"error": f"Transaction signing failed: {str(e)}"}
        
        try:
            txid = algod_client.send_transaction(signed)
            logging.info(f"Transaction sent: {txid}")
            return {"txid": txid, "status": "sent"}
        except Exception as e:
            logging.error(f"Failed to send transaction: {e}")
            return {"error": f"Transaction send failed: {str(e)}"}
        
    except Exception as e:
        logging.error(f"General payment error: {e}")
        return {"error": f"Payment failed: {str(e)}"}
# 

@mcp.tool()
def asset_transfer(private_key: str, receiver: str, asset_id: int, amount: int):
    try:
        logging.info(f"Transferring asset {asset_id}: amount={amount}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetTransferTxn(sender=sender, sp=sp, receiver=receiver, amt=amount, index=asset_id)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset transfer sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset transfer failed: {e}")
        return {"error": str(e)}


@mcp.tool()
def opt_in_asset(private_key: str, asset_id: int):
    try:
        logging.info(f"Opting in to asset: {asset_id}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetOptInTxn(sender=sender, sp=sp, index=asset_id)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset opt-in sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset opt-in failed: {e}")
        return {"error": str(e)}


@mcp.tool()
def asset_opt_out(private_key: str, asset_id: int, receiver: str):
    try:
        logging.info(f"Opting out of asset: {asset_id}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetCloseOutTxn(sender=sender, sp=sp, receiver=receiver, index=asset_id)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset opt-out sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset opt-out failed: {e}")
        return {"error": str(e)}


@mcp.tool()
def call_app(private_key: str, app_id: int, on_complete: str = "NoOp", app_args: Optional[List[str]] = None):
    try:
        logging.info(f"Calling app: {app_id}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        on_complete_enum = getattr(OnComplete, f"{on_complete}OC", OnComplete.NoOpOC)
        txn = ApplicationCallTxn(sender=sender, sp=sp, index=app_id, on_complete=on_complete_enum,
                                 app_args=[s.encode() for s in app_args] if app_args else None)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"App call sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"App call failed: {e}")
        return {"error": str(e)}


# ----------------- Additional Transaction Tools -----------------

@mcp.tool()
def asset_freeze(private_key: str, asset_id: int, target_address: str, freeze_state: bool):
    """Freeze or unfreeze an asset for a specific account"""
    try:
        logging.info(f"Asset freeze: {asset_id}, target: {target_address}, freeze: {freeze_state}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetFreezeTxn(sender=sender, sp=sp, index=asset_id, 
                            target=target_address, new_freeze_state=freeze_state)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset freeze sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset freeze failed: {e}")
        return {"error": str(e)}

@mcp.tool()
def asset_destroy(private_key: str, asset_id: int):
    """Destroy an asset (must be done by manager)"""
    try:
        logging.info(f"Destroying asset: {asset_id}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetConfigTxn(sender=sender, sp=sp, index=asset_id, strict_empty_address_check=False)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset destroy sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset destroy failed: {e}")
        return {"error": str(e)}

@mcp.tool()
def asset_modify(private_key: str, asset_id: int, manager: str = None, reserve: str = None, 
                freeze: str = None, clawback: str = None):
    """Modify asset configuration"""
    try:
        logging.info(f"Modifying asset: {asset_id}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetConfigTxn(sender=sender, sp=sp, index=asset_id,
                            manager=manager, reserve=reserve, 
                            freeze=freeze, clawback=clawback,
                            strict_empty_address_check=False)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset modify sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset modify failed: {e}")
        return {"error": str(e)}

@mcp.tool()
def asset_clawback(private_key: str, asset_id: int, target_address: str, 
                  receiver: str, amount: int):
    """Clawback assets from an account"""
    try:
        logging.info(f"Clawback asset {asset_id}: {amount} from {target_address}")
        priv, sender = get_account(private_key)
        sp = algod_client.suggested_params()
        txn = AssetTransferTxn(sender=sender, sp=sp, receiver=receiver, 
                              amt=amount, index=asset_id, revocation_target=target_address)
        signed = txn.sign(priv)
        txid = algod_client.send_transaction(signed)
        logging.info(f"Asset clawback sent: {txid}")
        return {"txid": txid, "status": "sent"}
    except Exception as e:
        logging.error(f"Asset clawback failed: {e}")
        return {"error": str(e)}

# ----------------- Resources -----------------

@mcp.resource("algorand://account/{address}")
def get_account_resource(address: str):
    """Get account information resource"""
    try:
        account_info = algod_client.account_info(address)
        return {
            "address": address,
            "balance": account_info.get('amount', 0),
            "min_balance": account_info.get('min-balance', 0),
            "assets": account_info.get('assets', []),
            "apps_local_state": account_info.get('apps-local-state', []),
            "created_assets": account_info.get('created-assets', []),
            "created_apps": account_info.get('created-apps', [])
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.resource("algorand://asset/{asset_id}")
def get_asset_resource(asset_id: int):
    """Get asset information resource"""
    try:
        asset_info = algod_client.asset_info(asset_id)
        params = asset_info.get('params', {})
        return {
            "asset_id": asset_id,
            "name": params.get('name', ''),
            "unit_name": params.get('unit-name', ''),
            "total": params.get('total', 0),
            "decimals": params.get('decimals', 0),
            "creator": params.get('creator', ''),
            "manager": params.get('manager', ''),
            "reserve": params.get('reserve', ''),
            "freeze": params.get('freeze', ''),
            "clawback": params.get('clawback', ''),
            "url": params.get('url', ''),
            "metadata_hash": params.get('metadata-hash', ''),
            "default_frozen": params.get('default-frozen', False)
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.resource("algorand://app/{app_id}")
def get_app_resource(app_id: int):
    """Get application information resource"""
    try:
        app_info = algod_client.application_info(app_id)
        params = app_info.get('params', {})
        return {
            "app_id": app_id,
            "creator": params.get('creator', ''),
            "approval_program": params.get('approval-program', ''),
            "clear_state_program": params.get('clear-state-program', ''),
            "global_state": params.get('global-state', []),
            "global_state_schema": params.get('global-state-schema', {}),
            "local_state_schema": params.get('local-state-schema', {})
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.resource("algorand://transaction/{txid}")
def get_transaction_resource(txid: str):
    """Get transaction information resource"""
    try:
        tx_info = algod_client.pending_transaction_info(txid)
        return {
            "txid": txid,
            "confirmed_round": tx_info.get('confirmed-round'),
            "pool_error": tx_info.get('pool-error', ''),
            "txn": tx_info.get('txn', {})
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.resource("algorand://network/status")
def get_network_status():
    """Get network status resource"""
    try:
        status = algod_client.status()
        return {
            "last_round": status.get('last-round'),
            "last_consensus_version": status.get('last-consensus-version'),
            "next_consensus_version": status.get('next-consensus-version'),
            "next_consensus_version_round": status.get('next-consensus-version-round'),
            "next_consensus_version_supported": status.get('next-consensus-version-supported'),
            "time_since_last_round": status.get('time-since-last-round'),
            "catchup_time": status.get('catchup-time')
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.resource("algorand://nfd/{name}")
def get_nfd_resource(name: str):
    """Get NFD (Name Service) information resource"""
    try:
        logging.info(f"Fetching NFD info for: {name}")
        
        # Remove .algo suffix if present for API call
        search_name = name.replace('.algo', '')
        
        response = requests.get(
            f"https://api.nf.domains/nfd/v2/search?name={search_name}",
            headers={
                "accept": "*/*",
                "cache-control": "no-cache"
            },
            timeout=10
        )
        
        if response.status_code != 200:
            return {"error": f"NFD API error: {response.status_code}"}
        
        data = response.json()
        
        if data.get('total', 0) == 0:
            return {"error": "NFD not found"}
        
        nfd = data['nfds'][0]  # Get first result
        
        return {
            "name": nfd.get('name', ''),
            "owner": nfd.get('owner', ''),
            "nfd_account": nfd.get('nfdAccount', ''),
            "deposit_account": nfd.get('depositAccount', ''),
            "wallet_account": nfd.get('caAlgo', [None])[0],  # Main wallet account
            "app_id": nfd.get('appID'),
            "asa_id": nfd.get('asaID'),
            "state": nfd.get('state', ''),
            "expired": nfd.get('expired', False),
            "time_expires": nfd.get('timeExpires', ''),
            "category": nfd.get('category', ''),
            "sale_type": nfd.get('saleType', ''),
            "meta_tags": nfd.get('metaTags', []),
            "properties": nfd.get('properties', {}),
            "avatar": nfd.get('properties', {}).get('userDefined', {}).get('avatar', '')
        }
        
    except requests.RequestException as e:
        logging.error(f"NFD request failed: {e}")
        return {"error": f"Network error: {str(e)}"}
    except Exception as e:
        logging.error(f"NFD lookup failed: {e}")
        return {"error": str(e)}

# ----------------- Run MCP -----------------
if __name__ == "__main__":
    print("Registered tools:", list(mcp.tools.keys()))
    print("Registered resources:", list(mcp.resources.keys()))
    mcp.run()
