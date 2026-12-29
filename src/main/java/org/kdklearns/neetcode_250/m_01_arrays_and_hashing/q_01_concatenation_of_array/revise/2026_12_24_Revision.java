package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_01_concatenation_of_array.revise;

class _2026_12_24_Revision {
    public int[] getConcatenation(int[] nums) {
        int n = nums.length;
        int[] answer = new int[n * 2];

        for (int i = 0; i < n * 2; i++) {
            answer[i] = i < n ? nums[i] : nums[i - n];
        }

        return answer;
    }
}
