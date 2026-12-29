package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_02_contains_duplicate.revise;

import java.util.Set;
import java.util.HashSet;

class _2026_12_28_Revision {
    public boolean containsDuplicate(int[] nums) {
        Set<Integer> set = new HashSet<>();

        for (int i = 0; i < nums.length; i++) {
            int num = nums[i];
            if (set.contains(num)) {
                return true;
            }
            set.add(num);
        }

        return false;
    }
}
