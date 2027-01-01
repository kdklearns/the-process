package org.kdklearns.neetcode_250.m_03_sliding_window.q_01_contains_duplicate_ii.revise;

import java.util.Set;
import java.util.HashSet;

class _2027_01_01_Revision {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        Set<Integer> window = new HashSet<>();
        for (int i = 0; i <= k && i < nums.length ; i++) {
            if (window.contains(nums[i])) {
                return true;
            }
            window.add(nums[i]);
        }
        
        // num to be flushed
        int l = 0;
        // num to be inserted
        int r = k + 1;

        while (r < nums.length) {
            // remove first
            window.remove(nums[l]);
            if (window.contains(nums[r])) {
                return true;
            }
            window.add(nums[r]);

            // move pointers
            l++;
            r++;
        }

        return false;
    }

}
