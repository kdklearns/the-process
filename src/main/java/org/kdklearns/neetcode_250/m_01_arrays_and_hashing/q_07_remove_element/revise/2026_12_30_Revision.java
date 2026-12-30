package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_07_remove_element.revise;

class _2026_12_30_Revision {

    // T.C. O(N) S.C. O(1)
    public int removeElement(int[] nums, int val) {
        int count = getCount(nums, val);

        int left = 0;
        int right = nums.length - 1;

        while (right >= nums.length - count && left < right) {
            if (nums[right] == val) {
                // move right pointer
                right--;
            } else if (nums[left] == val) {
                nums[left] = nums[right];
                nums[right] = val;
                // move both pointers
                left++;
                right--;
            } else {
                // just move the left pointer ahead
                left++;
            }
        }

        return nums.length - count;
    }

    private int getCount(int[] nums, int val) {
        int count = 0;
        for (int num: nums) {
            if (num == val) {
                count++;
            }
        }
        return count;
    }

}
