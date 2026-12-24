// finished, 78 steps
// An array that is a field, indexed by an argument in every call
//
//   known = [… 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, … +21
//                    ^n
//   ...
//   > if (known[n] != 0) return known[n];
//   Calls
//     go(12)
//     go(6)  ← here
//
//   n     = 6
//   known = [0, 0, 2, 3, 5, 7, 10, 13, 18, 23, 30, 37, 0, 0, 0, 0, 0, 0, … +32
//                              ^n
class Solution {
    int[] known = new int[50];

    int go(int n) {
        if (n < 2) return n;
        if (known[n] != 0) return known[n];
        return known[n] = go(n - 1) + go(n / 2);
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(12));
    }
}
