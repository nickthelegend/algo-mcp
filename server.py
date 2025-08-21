from mcp.server.fastmcp import FastMCP
from algosdk import account
from algosdk.transaction import (
    AssetConfigTxn, PaymentTxn, AssetTransferTxn,
    AssetOptInTxn, AssetCloseOutTxn, ApplicationCallTxn, OnComplete
)
from algosdk.v2client.algod import AlgodClient
from typing import List, Optional
import os

# ----------------- MCP Server -----------------
mcp = FastMCP("jntu-mcp")

ALGOD_URL = "https://testnet-api.algonode.cloud/"
ALGOD_TOKEN = ""
algod_client = AlgodClient(ALGOD_TOKEN, ALGOD_URL)


def get_account(private_key: str):
    """Convert private key to usable account tuple (private, address)."""
    addr = account.address_from_private_key(private_key)
    return private_key, addr


def submit_txn(signed_txn):
    """Send txn and wait for confirmation"""
    txid = algod_client.send_transaction(signed_txn)
    result = algod_client.pending_transaction_info(txid)
    return {"txid": txid, "confirmed-round": result.get("confirmed-round")}


# ----------------- MCP Tools -----------------

@mcp.tool()
def create_asset(private_key: str, asset_name: str, unit_name: str, total: int, decimals: int, url: str = None):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    txn = AssetConfigTxn(sender=sender, sp=sp, total=total, default_frozen=False,
                         unit_name=unit_name, asset_name=asset_name,
                         manager=sender, reserve=sender, freeze=sender, clawback=sender,
                         url=url, decimals=decimals)
    signed = txn.sign(priv)
    return submit_txn(signed)


@mcp.tool()
def payment(private_key: str, receiver: str, amount: int):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    txn = PaymentTxn(sender=sender, sp=sp, receiver=receiver, amt=amount)
    signed = txn.sign(priv)
    return submit_txn(signed)


@mcp.tool()
def asset_transfer(private_key: str, receiver: str, asset_id: int, amount: int):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    txn = AssetTransferTxn(sender=sender, sp=sp, receiver=receiver, amt=amount, index=asset_id)
    signed = txn.sign(priv)
    return submit_txn(signed)


@mcp.tool()
def opt_in_asset(private_key: str, asset_id: int):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    txn = AssetOptInTxn(sender=sender, sp=sp, index=asset_id)
    signed = txn.sign(priv)
    return submit_txn(signed)


@mcp.tool()
def asset_opt_out(private_key: str, asset_id: int, receiver: str):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    txn = AssetCloseOutTxn(sender=sender, sp=sp, receiver=receiver, index=asset_id)
    signed = txn.sign(priv)
    return submit_txn(signed)


@mcp.tool()
def call_app(private_key: str, app_id: int, on_complete: str = "NoOp", app_args: Optional[List[str]] = None):
    priv, sender = get_account(private_key)
    sp = algod_client.suggested_params()
    on_complete_enum = getattr(OnComplete, f"{on_complete}OC", OnComplete.NoOpOC)
    txn = ApplicationCallTxn(sender=sender, sp=sp, index=app_id, on_complete=on_complete_enum,
                             app_args=[s.encode() for s in app_args] if app_args else None)
    signed = txn.sign(priv)
    return submit_txn(signed)


# ----------------- Run MCP -----------------
if __name__ == "__main__":
    print("Registered tools:", list(mcp.tools.keys()))
    mcp.run()
