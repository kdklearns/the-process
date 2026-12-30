# Attempts: Best Time to Buy and Sell Stock II

| # | When             | What   | Code    | Result                | Cases   | Your time | Runtime         | Memory           |
|---|------------------|--------|---------|-----------------------|---------|-----------|-----------------|------------------|
| 2 | 2026-11-05 15:59 | submit | website | ✓ Accepted            | 203/203 |           | 1 ms, beats 30% | 46 MB, beats 48% |
| 1 | 2026-11-05 15:54 | submit | website | ✗ Time Limit Exceeded | 7/203   |           |                 |                  |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/best-time-to-buy-and-sell-stock-ii/submissions/2189993553/)

```text
Runtime: 1 ms, beats 30%

██
██
██
██
██ ▇▇ ▃▃ ▁▁ ▁▁ ▁▁
0  1  2  3  4  5 ms
   ▲ you
```

> Needs intuition, but once the pattern strikes, easy to implement.

## 1: Time Limit Exceeded

[On LeetCode](https://leetcode.com/problems/best-time-to-buy-and-sell-stock-ii/submissions/2189990507/)

```text
Input:    prices = [3,3]
Expected: 0
```

**What fixed it**

```diff
 class Solution {
     public int maxProfit(int[] prices) {
         int n = prices.length;

         // edge case
         if (n == 1) {
             return 0;
         }

         // pointers
         int buy = 0;
         int sell = 0;

         // carry forwarding sum using two pointers
         int max = 0;
         while (buy < n && sell < n) {
             if (buy == sell) {
                 sell++;
                 continue;
-            } else if (prices[sell] < prices[buy]) {
+            } else if (prices[sell] <= prices[buy]) {
                 buy = sell;
                 continue;
             }

             // letting the pointer travel, as long as ascending/increasing profit
             while (sell > 0 && sell < n && prices[sell] > prices[sell - 1]) {
                 sell++;
             }

             // resetting sell pointer to where highest current price lies
             sell--;

             int profit = prices[sell] - prices[buy];
             max += profit;

             // updating both pointers
             buy = sell;
             sell++;
         }

         return max;
     }
 }
```
