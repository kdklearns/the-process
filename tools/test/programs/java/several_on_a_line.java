// finished, 18 steps
// A line is a step each time it starts. A for loop on one line starts only once.
//
//   > while (i < n) i++;
//   n = 3
//   i = 2
//   ...
//   > for (int j = 0; j < 2; j++) { i += j; i++; }
//   n = 3
//   i = 3
//
//   > int k = Math.max(two(i),
//   n = 3
//   i = 6
//   ...
//   > two(same(i)));
//   ↩ same returned 6
//   n = 3
//   i = 6
//
//   > int two(int x) { return x * 2; }
//   Calls
//     go(3)
//     two(6)  ← here
//
//   x = 6
//   ...
//   > return k > 3 ? two(k) : two(-k);
//   ↩ two returned 24
//   n = 3
//   i = 6
//   k = 12
class Solution {
    int go(int n) {
        int i = 0;
        while (i < n) i++;
        for (int j = 0; j < 2; j++) { i += j; i++; }
        int k = Math.max(two(i),
                two(same(i)));
        return k > 3 ? two(k) : two(-k);
    }

    int two(int x) { return x * 2; }

    int same(int x) { return x; }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(3));
    }
}
