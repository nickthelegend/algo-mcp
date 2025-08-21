# Algorand MCP Server

A Model Context Protocol (MCP) server for Algorand blockchain operations on testnet.

## Features

- **Payment Transactions**: Send ALGO between accounts
- **Asset Management**: Create, transfer, opt-in, and opt-out of assets
- **Application Calls**: Interact with smart contracts
- **Account Info**: Get account details and addresses

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python server.py
```

## Available Tools

### 1. `payment`
Send ALGO from one account to another.

**Parameters:**
- `private_key` (string): Sender's private key
- `receiver` (string): Receiver's Algorand address (58 characters)
- `amount` (int): Amount in microAlgos (1 ALGO = 1,000,000 microAlgos)

**Example:**
```json
{
  "name": "payment",
  "arguments": {
    "private_key": "your_private_key_here",
    "receiver": "RECEIVER_ADDRESS_HERE",
    "amount": 1000000
  }
}
```

### 2. `create_asset`
Create a new Algorand Standard Asset (ASA).

**Parameters:**
- `private_key` (string): Creator's private key
- `asset_name` (string): Asset name
- `unit_name` (string): Unit name (ticker)
- `total` (int): Total supply
- `decimals` (int): Number of decimal places
- `url` (string, optional): Asset URL

**Example:**
```json
{
  "name": "create_asset",
  "arguments": {
    "private_key": "your_private_key_here",
    "asset_name": "My Token",
    "unit_name": "MTK",
    "total": 1000000,
    "decimals": 2,
    "url": "https://example.com"
  }
}
```

### 3. `asset_transfer`
Transfer assets between accounts.

**Parameters:**
- `private_key` (string): Sender's private key
- `receiver` (string): Receiver's address
- `asset_id` (int): Asset ID to transfer
- `amount` (int): Amount to transfer

### 4. `opt_in_asset`
Opt into an asset to receive it.

**Parameters:**
- `private_key` (string): Account's private key
- `asset_id` (int): Asset ID to opt into

### 5. `asset_opt_out`
Opt out of an asset and close the position.

**Parameters:**
- `private_key` (string): Account's private key
- `asset_id` (int): Asset ID to opt out of
- `receiver` (string): Address to send remaining assets to

### 6. `call_app`
Call an Algorand application (smart contract).

**Parameters:**
- `private_key` (string): Caller's private key
- `app_id` (int): Application ID
- `on_complete` (string): Action type (default: "NoOp")
- `app_args` (array, optional): Application arguments

### 7. `get_account_info`
Get account address from private key (debug tool).

**Parameters:**
- `private_key` (string): Account's private key

### 8. `asset_freeze`
Freeze or unfreeze an asset for a specific account.

**Parameters:**
- `private_key` (string): Freeze manager's private key
- `asset_id` (int): Asset ID to freeze/unfreeze
- `target_address` (string): Address to freeze/unfreeze
- `freeze_state` (bool): true to freeze, false to unfreeze

### 9. `asset_destroy`
Destroy an asset (must be done by asset manager).

**Parameters:**
- `private_key` (string): Asset manager's private key
- `asset_id` (int): Asset ID to destroy

### 10. `asset_modify`
Modify asset configuration parameters.

**Parameters:**
- `private_key` (string): Asset manager's private key
- `asset_id` (int): Asset ID to modify
- `manager` (string, optional): New manager address
- `reserve` (string, optional): New reserve address
- `freeze` (string, optional): New freeze address
- `clawback` (string, optional): New clawback address

### 11. `asset_clawback`
Clawback assets from an account (must be done by clawback address).

**Parameters:**
- `private_key` (string): Clawback manager's private key
- `asset_id` (int): Asset ID to clawback
- `target_address` (string): Address to clawback from
- `receiver` (string): Address to send clawed back assets to
- `amount` (int): Amount to clawback

## Getting Started

1. **Get Testnet ALGOs**: Visit [Algorand Testnet Dispenser](https://dispenser.testnet.aws.algodev.network/) to fund your account

2. **Generate Account**: Use Algorand SDK or wallet to generate a private key and address

3. **Test Payment**:
```json
{
  "name": "payment",
  "arguments": {
    "private_key": "your_private_key",
    "receiver": "target_address",
    "amount": 1000000
  }
}
```

## Error Handling

All tools include comprehensive error handling and logging:
- Invalid addresses are caught and reported
- Network errors are logged with details
- Transaction failures include specific error messages

## Network Configuration

- **Network**: Algorand Testnet
- **Node**: `https://testnet-api.algonode.cloud:443`
- **Explorer**: [TestNet AlgoExplorer](https://testnet.algoexplorer.io/)

## Security Notes

- Never share private keys
- Only use testnet for development
- Validate all addresses before transactions
- Keep private keys secure and never commit them to version control

## Resources

The server provides several resources for querying blockchain data:

### Account Resource
`algorand://account/{address}` - Get account information including balance, assets, and apps

### Asset Resource
`algorand://asset/{asset_id}` - Get asset information including metadata and configuration

### Application Resource
`algorand://app/{app_id}` - Get application information including global state and schemas

### Transaction Resource
`algorand://transaction/{txid}` - Get transaction status and details

### Network Status Resource
`algorand://network/status` - Get current network status and round information

### NFD Resource
`algorand://nfd/{name}` - Get NFD (Name Service) information for a domain name

**Example:** `algorand://nfd/nivesh` or `algorand://nfd/nivesh.algo`

**Returns:**
- `name` - Full NFD name (e.g., "nivesh.algo")
- `owner` - Current owner address
- `wallet_account` - Main wallet address associated with the NFD
- `nfd_account` - NFD registry account
- `deposit_account` - Deposit account
- `app_id` - Application ID
- `asa_id` - Asset ID
- `state` - Current state (owned, available, etc.)
- `expired` - Whether the NFD is expired
- `time_expires` - Expiration timestamp
- `category` - NFD category
- `avatar` - Avatar URL if set
- `properties` - Additional properties and metadata

## Logging

The server includes detailed logging for debugging:
- Transaction creation and signing
- Network requests and responses
- Error details and stack traces

Check console output for detailed operation logs.