# Attempts: Best Time to Buy and Sell Stock

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|-----------------|--------------------|
| 2 | 2026-11-10 18:11 | submit | website | ✓ Accepted     | 213/213 |           | 1 ms, beats 99% | 93.8 MB, beats 79% |
| 1 | 2026-11-10 18:11 | submit | website | ✗ Wrong Answer | 34/213  |           |                 |                    |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/submissions/2193161387/)

```text
Runtime: 1 ms, beats 99%

   ██
   ██ ▆▆
   ██ ██
   ██ ██ ▁▁
▁▁ ██ ██ ██ ▁▁
0  1  2  3  4 ms
   ▲ you
```

> Fairly simple.

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/submissions/2193161174/)

```text
Input:    prices = [1,2]
Expected: 1
Got:      2
```

**What fixed it**

```diff
 class Solution {
     public int maxProfit(int[] prices) {
         int answer = 0;
         int buy = prices[0];
         for (int i = 0; i < prices.length; i++) {
             if (prices[i] < buy) {
                 buy = prices[i];
             }
             if (prices[i] - buy > answer) {
-                answer = prices[i];
+                answer = prices[i] - buy;
             }
         }
         return answer;
     }
 }
```
