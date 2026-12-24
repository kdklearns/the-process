// crashed, 8 steps
// Its message comes from a method of the solution, which must not be recorded as well.
//
//   > if (n == 0) throw new Oops();
//   ✗ Solution$Oops: made here
//   Calls
//     go(3)
//     go(2)
//     go(1)
//     go(0)  ← here
//
//   n = 0
class Solution {
    static class Oops extends RuntimeException {
        public String getMessage() {
            String message = "made here";
            return message;
        }
    }

    int go(int n) {
        if (n == 0) throw new Oops();
        return go(n - 1);
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().go(3);
    }
}
