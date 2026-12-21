#!/usr/bin/env python3
"""
Ledgerfall flag/info service for ledgerfall-beginner-overflow. Deploys
LoyaltyPoints against the local Anvil node at boot, then serves:
  GET /          -- banner: story, RPC info, dev accounts, contract address
                    + ABI + full Solidity source
  GET /flags     -- which of flags 1-5 are unlocked right now, checked live
                    against real on-chain state (never a file)
"""
import json
import os
import re
import sys
import time

from flask import Flask, jsonify
from web3 import Web3

sys.path.insert(0, "/opt")
from generate_flags import flag_for  # noqa: E402

CTF_SECRET = os.environ["CTF_SECRET"]
RPC_URL = "http://127.0.0.1:8545"
ANVIL_LOG = "/opt/anvil.log"
OVERFLOW_THRESHOLD = 2 ** 250  # a balance this large can only come from the wrap, never a real deposit


def read_anvil_accounts():
    for _ in range(60):
        if os.path.exists(ANVIL_LOG):
            text = open(ANVIL_LOG).read()
            addrs = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{40})", text)
            keys = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{64})", text)
            if len(addrs) >= 10 and len(keys) >= 10:
                return list(zip(addrs[:10], keys[:10]))
        time.sleep(1)
    raise RuntimeError("never found 10 accounts + keys in anvil's log")


ACCOUNTS = read_anvil_accounts()
DEPLOYER = ACCOUNTS[0]
PLAYER_ACCOUNTS = ACCOUNTS[1:]

ARTIFACT_PATH = "/opt/out/LoyaltyPoints.sol/LoyaltyPoints.json"
SOURCE_PATH = "/opt/src/LoyaltyPoints.sol"

app = Flask(__name__)
w3 = Web3(Web3.HTTPProvider(RPC_URL))
state = {}


def wait_for_anvil():
    for _ in range(60):
        try:
            if w3.is_connected():
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("anvil never came up")


def deploy():
    with open(ARTIFACT_PATH) as f:
        artifact = json.load(f)
    abi = artifact["abi"]
    bytecode = artifact["bytecode"]["object"]

    deployer_addr = Web3.to_checksum_address(DEPLOYER[0])
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    nonce = w3.eth.get_transaction_count(deployer_addr)
    tx = Contract.constructor().build_transaction({
        "from": deployer_addr,
        "nonce": nonce,
        "value": w3.to_wei(5, "ether"),
        "gas": 2_000_000,
        "gasPrice": w3.to_wei(1, "gwei"),
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=DEPLOYER[1])
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    state["address"] = receipt["contractAddress"]
    state["abi"] = abi
    state["contract"] = w3.eth.contract(address=state["address"], abi=abi)
    print(f"[flagd] LoyaltyPoints deployed at {state['address']}", flush=True)


def flag_n(n):
    return flag_for(n, CTF_SECRET)


@app.route("/")
def banner():
    with open(SOURCE_PATH) as f:
        source = f.read()
    accounts_txt = "\n".join(
        f"  [{i}] {addr}  (private key: {pk})" for i, (addr, pk) in enumerate(ACCOUNTS)
    )
    return (
        "== Ledgerfall Labs -- Case 2: LoyaltyPoints ==\n\n"
        "RPC endpoint: this box's published RPC port, JSON-RPC / Anvil-compatible.\n"
        f"LoyaltyPoints contract address: {state.get('address', '(deploying...)')}\n\n"
        "Dev accounts (fixed test mnemonic, no real value -- use any of [1]-[9] "
        "as your own wallet; [0] is reserved for the box's own deployer):\n"
        f"{accounts_txt}\n\n"
        "Contract source:\n"
        f"{source}\n\n"
        "Check GET /flags for your current progress.\n"
    ), 200, {"Content-Type": "text/plain"}


@app.route("/flags")
def flags():
    out = {}
    out["1"] = flag_n(1)  # recon freebie
    out["2"] = flag_n(2)  # source-read freebie

    contract = state["contract"]

    player_has_deposited = any(
        contract.functions.balances(Web3.to_checksum_address(addr)).call() > 0
        for addr, _ in PLAYER_ACCOUNTS
    )
    out["3"] = flag_n(3) if player_has_deposited else "locked -- deposit() from a player account first"

    player_overflowed = any(
        contract.functions.balances(Web3.to_checksum_address(addr)).call() > OVERFLOW_THRESHOLD
        for addr, _ in PLAYER_ACCOUNTS
    )
    out["4"] = flag_n(4) if player_overflowed else "locked -- trigger the unchecked-arithmetic wraparound first"

    solved = contract.functions.isSolved().call()
    out["5"] = flag_n(5) if solved else "locked -- drain the contract's real ETH balance to zero"

    return jsonify(out)


if __name__ == "__main__":
    wait_for_anvil()
    deploy()
    app.run(host="0.0.0.0", port=8547)
