package org.kdklearns.neetcode_250.m_02_two_pointers.q_02_valid_palindrome.revise;

class _2026_12_28_Revision {
    public boolean isPalindrome(String s) {
        s = s.toLowerCase();
        StringBuilder sb = new StringBuilder();

        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (isValidChar(ch)) {
                sb.append(ch);
            }
        }

       int left = 0, right = sb.length() - 1; 
       while (left < right) {
           if (sb.charAt(left) != sb.charAt(right)) {
                return false;
           }

           left++;
           right--;
       }

       return true;
    }

    private boolean isValidChar(char ch) {
        boolean upper = ch >= 'A' && ch <= 'Z';
        boolean lower = ch >= 'a' && ch <= 'z';
        boolean digit = ch >= '0' && ch <= '9';

        return upper || lower || digit;
    }
}
