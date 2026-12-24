// finished, 90 steps
// Index variables under the letters of a text. Also with characters that need care, and no text at all.
//
//   > if (s.charAt(left) != c) left = right;
//   s      = "aabc"
//             ^left
//               ^right
//   places = {'a'=1}
//   copy   = "aé→aé→"
//   left   = 0
//   right  = 2
//   c      = 'b'
//   ...
//   s      = ""
//   places = {}
//   copy   = ""
//   left   = 0
//   ...
//   s      = "a\tb"q\\ 😀\u0001x"
//   places = {' '=6, '�'=8, 'a'=0, 'q'=4, 'b'=2, '"'=3, '\t'=1, '\\'=5, '�'=7}
class Solution {
    int read(String s) {
        Map<Character, Integer> places = new HashMap<>();
        StringBuilder copy = new StringBuilder();
        int left = 0;
        for (int right = 0; right < s.length(); right++) {
            char c = s.charAt(right);
            if (s.charAt(left) != c) left = right;
            places.put(c, right);
            copy.append(c).append("é→");
        }
        return places.size();
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().read("aabc"));
        System.out.println(new Solution().read(""));
        System.out.println(new Solution().read("a\tb\"q\\ 😀\u0001x"));
    }
}
