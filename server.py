from mcp.server.fastmcp import FastMCP
from algosdk import account
from algosdk.transaction import (
    AssetConfigTxn, PaymentTxn, AssetTransferTxn,
    AssetOptInTxn, AssetCloseOutTxn, ApplicationCallTxn, OnComplete
)
from algosdk.v2client.algod import AlgodClient
from typing import List, Optional
import os
import logging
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


# ----------------- Run MCP -----------------
if __name__ == "__main__":
    print("Registered tools:", list(mcp.tools.keys()))
    mcp.run()
