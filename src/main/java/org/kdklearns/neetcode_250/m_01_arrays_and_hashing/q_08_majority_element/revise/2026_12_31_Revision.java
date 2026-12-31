package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_08_majority_element.revise;

class _2026_12_31_Revision {

    // T.C. O(N), S.C. O(1)
    public int majorityElement(int[] nums) {
        // voting algo
        int candidate = nums[0];
        int votes = 1;

        for (int num: nums) {
            if (num == candidate) {
                votes++;
            } else {
                votes--;
                if (votes == 0) {
                    candidate = num;
                    votes = 1;
                }
            }
        }

        return candidate;
    }
}
