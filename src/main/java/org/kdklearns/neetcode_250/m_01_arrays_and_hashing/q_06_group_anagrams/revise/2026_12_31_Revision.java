package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_06_group_anagrams.revise;

import java.util.List;
import java.util.ArrayList;

import java.util.Map;
import java.util.HashMap;

import java.util.Arrays;

class _2026_12_31_Revision {

    // T.C. O(N * M), S.C. O(N)
    public List<List<String>> groupAnagrams(String[] strs) {
        Map<String, List> groups = new HashMap<>();
        
        for (String str: strs) {
            String key = transform(str);
            if (groups.containsKey(key)) {
                groups.get(key).add(str);
            } else {
                List<String> anagrams = new ArrayList<>();
                anagrams.add(str);
                groups.put(key, anagrams);
            }
        }

        List<List<String>> answer = new ArrayList<>();
        for (List<String> anagrams: groups.values()) {
            answer.add(anagrams);
        }

        return answer;
    }

    private String transform(String str) {
        int[] arr = new int[26];
        for (int i = 0; i < str.length(); i++) {
            arr[str.charAt(i) - 'a']++;
        }
        return Arrays.toString(arr);
    }
}
