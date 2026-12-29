package org.kdklearns.neetcode_250.m_02_two_pointers.q_01_reverse_string.revise;

class _2026_12_28_Revision {
    public void reverseString(char[] s) {
        int left = 0;
        int right = s.length - 1;

        while (left < right) {
            char temp = s[left];
            s[left] = s[right];
            s[right] = temp;

            // update pointers
            left++;
            right--;
        }
    }
}
