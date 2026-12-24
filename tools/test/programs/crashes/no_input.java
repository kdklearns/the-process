// crashed, 1 step
// The program can't ask for anything: there's no one to type it.
//
//   > return x * 2;
//   x = 2
class Solution {
    int twice(int x) {
        return x * 2;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().twice(2));
        System.out.println(new Solution().twice(new Scanner(System.in).nextInt()));
    }
}
