# Ledgerfall Labs -- LoyaltyPoints

![banner](banner.jpeg)

**Difficulty: Beginner tier.** Second box of **Ledgerfall**, a new
8-tier blockchain/smart-contract security game -- a separate ladder
from [The Halcyon Protocol](https://github.com/A3lxq?tab=repositories&q=synnefo-)
series.

This box: a local Anvil (Foundry) devnet running `LoyaltyPoints.sol`.
Deposit more than its 1-ether reward threshold, call
`claimLoyaltyBonus()`, and a deliberately `unchecked` gap calculation
underflows -- then overflows the balance it feeds into -- turning a
small real deposit into a redeemable balance far larger than the
contract actually holds. 10 real flags, no decoys.

> "The gap calculation looked like it would always be cheap and always
> be positive, so wrapping it in `unchecked` felt safe." — see
> [`STORY.md`](STORY.md) for the full case file.

## Running it

This box is built and provisioned per-team by
[ctf-orchestrator](https://github.com/A3lxq/CTF-orchestrator) (Docker
backend) -- this repo holds the box's own source, which the
orchestrator pulls in as a git submodule under its own
`boxes-src/ledgerfall-beginner-overflow/`.

To build and run it standalone for testing (from this repo's root):
```bash
docker build -t ctf-boxes/ledgerfall-beginner-overflow:latest -f docker/Dockerfile .
docker run -d -e CTF_SECRET=<any-string> \
    -p 8545:8545 -p 8547:8547 -p 2222:22 \
    ctf-boxes/ledgerfall-beginner-overflow:latest
```

Then point any `web3.py`/Foundry client at `http://<host>:8545`, and
`curl http://<host>:8547/` for the banner (contract address, ABI,
source, and a set of pre-funded dev accounts to use as your own
wallet) and `curl http://<host>:8547/flags` for live flag status.

## More

- [`STORY.md`](STORY.md) — the in-universe case file
