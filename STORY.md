# Case File 2: LoyaltyPoints

Ledgerfall Labs' points vault pays out a bonus to any depositor sitting
below a one-ether threshold -- a small loyalty nudge meant to encourage
smaller accounts to top up. Solidity 0.8 reverts on overflow and
underflow by default, which is exactly why the engineer who wrote
`claimLoyaltyBonus` had to go out of their way to turn that protection
back off: the gap calculation looked like it would always be cheap and
always be positive, so wrapping it in `unchecked` felt like a safe
places to shave a little gas.

Wren Castellano doesn't even need to deposit much to find the edge:
cross the threshold by one wei, call the bonus function, and the gap
calculation that was supposed to measure "how far below the threshold
am I" measures a negative number instead -- which, unchecked, doesn't
revert. It wraps all the way around to a number so large it no longer
means anything, and that number becomes a balance real ETH can be
redeemed against.
