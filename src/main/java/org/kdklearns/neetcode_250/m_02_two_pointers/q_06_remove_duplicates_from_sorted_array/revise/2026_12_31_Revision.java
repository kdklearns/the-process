package org.kdklearns.neetcode_250.m_02_two_pointers.q_06_remove_duplicates_from_sorted_array.revise;

class _2026_12_31_Revision {

    // T.C. O(N), S.C. O(1)
    public int removeDuplicates(int[] nums) {
        // Approach
        // Iterate the array once and count the number of unique elements
        // Initialize two pointers, both initially at the 1st index
        // Slide the right pointer until a uniquer element is foung and supply that value to the left pointer
        // Slide the left pointer by one as each unique value fills until the window, which is from 0 till 
        // count - 1
        
        int count = getCount(nums);
        int l = 0;
        int r = 0;

        while (l < count - 1 && r < nums.length) {
            while (r < nums.length && nums[r] == nums[l]) {
                r++;
            }
            // okay so nums[r] points at the next unique element
            // move the left pointer by one, and copy the value
            l++;
            nums[l] = nums[r];
        }

        return count;
    }

    private int getCount(int[] nums) {
        int count = 1;
        for (int i = 1; i < nums.length; i++) {
            if (nums[i] != nums[i - 1]) {
                count++;
            }
        }

        return count;
    }
}
