// finished, 13 steps
// A place for each letter. The solution itself is the root.
//
//   this = (•)
//
//   •‹this›
//   ├─ a •
//   └─ p •
//   ...
//   •‹this›
//   ├─ a •
//   │  └─ z •
//   └─ p ✓
class Solution {
    Solution[] next = new Solution[26];
    boolean end;

    void grow() {
        next[0] = new Solution();
        next[15] = new Solution();
        next[0].next[25] = new Solution();
        next[15].end = true;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().grow();
    }
}
