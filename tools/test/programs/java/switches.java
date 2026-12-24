// finished, 31 steps
// Every kind of switch and of returned value. The recorder looks for the returns in the bytecode.
//
//   > case 7000 -> 1;
//   n = 7
//
//   > };
//   n = 7
//   ...
//   > switch (s) {
//   n   = 7
//   big = 1
//   s   = "k7"
//   ...
//   > if (o instanceof Integer i && i > 3) return i + big;
//   n   = 41020
//   big = 1
//   s   = "k7"
//   q   = 5
//   d   = 2.5
//   m   = [[0, 0, 0], [0, 0, 0]]
//   o   = 41020
//   ...
//   > int[] anArray() { return new int[]{1}; }
class Solution {
    int go(int n) {
        switch (n) {
            case 1: return 10;
            case 2: return 20;
            case 3: n = 7; break;
            default: return -1;
        }
        int big = switch (n * 1000) {
            case 7000 -> 1;
            case 90000 -> 2;
            case -5 -> 3;
            default -> 4;
        };
        String s = "k" + n;
        switch (s) {
            case "k7": n += 1; break;
            case "zz": n += 2;
        }
        long q = 5L;
        double d = 2.5;
        int[][] m = new int[2][3];
        n += 1000;
        n += 40000;
        synchronized (this) {
            n += (int) (q * d);
        }
        Object o = n;
        if (o instanceof Integer i && i > 3) return i + big;
        return n;
    }

    long aLong() { return 5L; }
    double aDouble() { return 1.5; }
    float aFloat() { return 2f; }
    String nothing() { return null; }
    boolean aBoolean() { return true; }
    char aChar() { return 'x'; }
    int[] anArray() { return new int[]{1}; }
}

class Test {
    public static void main(String[] args) {
        Solution s = new Solution();
        for (int i = 0; i < 4; i++) System.out.println(s.go(i));
        System.out.println(s.aLong() + s.aDouble() + s.aFloat() + s.nothing() + s.aBoolean() + s.aChar() + s.anArray().length);
    }
}
