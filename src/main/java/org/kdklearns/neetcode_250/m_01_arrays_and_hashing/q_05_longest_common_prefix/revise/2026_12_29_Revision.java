package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_05_longest_common_prefix.revise;

class _2026_12_29_Revision {
    public String longestCommonPrefix(String[] strs) {
        int minLen = Integer.MAX_VALUE;

        for (int i = 0; i < strs.length; i++) {
            if (strs[i].length() < minLen) {
                minLen = strs[i].length();
            }
        }

        StringBuilder sb = new StringBuilder();

        // reset minLen to escape edge case when len(strs) = 0
        minLen = minLen != Integer.MAX_VALUE ? minLen : -1;
        
        for (int i = 0; i < minLen; i++) {
            char ch = strs[0].charAt(i);
            for (int j = 1; j < strs.length; j++) {
                if (strs[j].charAt(i) != ch) {
                    return sb.toString();
                }
            }
            sb.append(ch);
        }

        return sb.toString();
    }
}
