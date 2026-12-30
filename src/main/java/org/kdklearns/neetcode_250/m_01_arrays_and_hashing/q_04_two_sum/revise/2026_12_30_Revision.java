package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.revise;

import java.util.Map;
import java.util.HashMap;

class _2026_12_30_Revision {

    // T.C. O(N), S.C. O(N)
    public int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> pairs = new HashMap<>();
        int[] ans = new int[2];

        for (int i = 0; i < nums.length; i++) {
            int num = nums[i];
            int numPair = target - num;
            if (pairs.containsKey(numPair)) {
                int idx = pairs.get(numPair);
                ans[0] = idx < i ? idx : i;
                ans[1] = idx > i ? idx : i;
                break;
            }
            pairs.put(num, i);
        }

        return ans;
    }
}
