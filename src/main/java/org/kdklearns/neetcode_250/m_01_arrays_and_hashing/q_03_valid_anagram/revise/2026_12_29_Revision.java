package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_03_valid_anagram.revise;

class _2026_12_29_Revision {
    public boolean isAnagram(String s, String t) {
        // edge case
        if (s.length() != t.length()) {
            return false;
        }

        char[] freq = new char[26];

        for (int i = 0; i < s.length(); i++) {
            freq[s.charAt(i) - 'a']++;
        }

        for (int i = 0; i < t.length(); i++) {
            char ch = t.charAt(i);
            if (freq[ch - 'a'] > 0) {
                freq[ch - 'a']--;
            } else {
                return false;
            }
        }

        return true;
    }
}
