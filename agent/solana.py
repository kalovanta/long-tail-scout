"""Solana mint inspection via the public Solana JSON-RPC (stdlib only).

Parses the SPL Token mint account layout directly:
  offset 0   : mint_authority COption<Pubkey>  (4-byte tag + 32 bytes)
  offset 36  : supply u64 (little endian)
  offset 44  : decimals u8
  offset 45  : is_initialized bool
  offset 46  : freeze_authority COption<Pubkey> (4-byte tag + 32 bytes)

A live mint authority means the issuer can print more supply at any time;
a live freeze authority means they can freeze holder accounts. Both are
first-class risk flags for new long-tail tokens.
"""
import base64
import json
import struct
import time
import urllib.error
import urllib.request

RPC = "https://api.mainnet-beta.solana.com"
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(raw: bytes) -> str:
    n = int.from_bytes(raw, "big")
    out = ""
    while n > 0:
        n, r = divmod(n, 58)
        out = B58[r] + out
    pad = len(raw) - len(raw.lstrip(b"\x00"))
    return "1" * pad + (out or "")


def get_mint_info(address: str, timeout=20):
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
        "params": [address, {"encoding": "base64"}],
    }).encode()
    req = urllib.request.Request(RPC, data=body,
                                 headers={"Content-Type": "application/json"})
    resp = None
    for attempt in range(3):  # public RPC throttles bursts; back off
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                resp = json.loads(r.read().decode())
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    value = (resp.get("result") or {}).get("value")
    if not value:
        return {"address": address, "found": False}
    raw = base64.b64decode(value["data"][0])
    if len(raw) < 82:
        return {"address": address, "found": True, "is_token_mint": False}
    mint_tag = struct.unpack_from("<I", raw, 0)[0]
    mint_auth = b58encode(raw[4:36]) if mint_tag == 1 else None
    supply = struct.unpack_from("<Q", raw, 36)[0]
    decimals = raw[44]
    freeze_tag = struct.unpack_from("<I", raw, 46)[0]
    freeze_auth = b58encode(raw[50:82]) if freeze_tag == 1 else None
    return {
        "address": address,
        "found": True,
        "is_token_mint": True,
        "owner_program": value.get("owner"),
        "mint_authority": mint_auth,      # None = renounced
        "freeze_authority": freeze_auth,  # None = renounced
        "supply_raw": supply,
        "supply": supply / (10 ** decimals),
        "decimals": decimals,
        "source": f"Solana RPC getAccountInfo ({RPC})",
    }
