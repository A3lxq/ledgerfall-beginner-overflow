// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title LoyaltyPoints
/// @notice Ledgerfall Labs' points-for-ETH vault. Solidity 0.8+ reverts on
/// overflow/underflow by default, so the developer who wrote
/// `claimLoyaltyBonus` wrapped its arithmetic in `unchecked` "for gas" --
/// on the unstated assumption that the gap calculation could never go
/// negative. It can.
contract LoyaltyPoints {
    mapping(address => uint256) public balances;
    uint256 public constant REWARD_THRESHOLD = 1 ether;

    constructor() payable {}

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    /// @notice Below the threshold, credits 10% of the remaining gap as a
    /// loyalty bonus. Above the threshold, `REWARD_THRESHOLD - bal`
    /// underflows (unchecked) to a value just under 2**256, and adding a
    /// tenth of that back onto `bal` (also unchecked) wraps the balance to
    /// an enormous number instead of reverting.
    function claimLoyaltyBonus() external {
        uint256 bal = balances[msg.sender];
        unchecked {
            uint256 gap = REWARD_THRESHOLD - bal;
            balances[msg.sender] = bal + gap / 10;
        }
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "insufficient balance");
        balances[msg.sender] -= amount;
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "transfer failed");
    }

    function isSolved() public view returns (bool) {
        return address(this).balance == 0;
    }
}
