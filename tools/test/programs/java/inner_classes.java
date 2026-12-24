// finished, 36 steps
// Classes within the solution, with and without a name, and fields of every kind
//
//   > int result = a * b;
//   ↩ lambda in go returned 3
//   Calls
//     go(0)
//     apply(3, 4)  ← here
//
//   a = 3
//   b = 4
//   ...
//   > return add.apply(1, 2) + times.apply(3, 4);
//   ↩ apply returned 12
//   x     = 0
//   add   = λ
//   times = Solution$1{}
//   pair  = Pair{first="k", second=[1, 2]}
//   pairs = [Pair{first=1, second=2}, Pair{first=3, second=4}]
//   steps = [[0, 1], [1, 0]]
//   names = ["a", null, "c"]
//   boxed = 1000
//   longs = [1, 2]
//   seen  = [[false, true], [true, false]]
//   none  = []
class Solution {
    static class Pair<K, V> {
        K first;
        V second;

        Pair(K first, V second) {
            this.first = first;
            this.second = second;
        }
    }

    interface Operation {
        int apply(int a, int b);
    }

    int[][] steps = {{0, 1}, {1, 0}};
    String[] names = {"a", null, "c"};
    Integer boxed;
    long[] longs = {1L, 2L};
    boolean[][] seen = new boolean[2][2];
    double[] none = {};

    int go(int x) {
        Operation add = (a, b) -> a + b;
        Operation times = new Operation() {
            public int apply(int a, int b) {
                int result = a * b;
                return result;
            }
        };
        Pair<String, List<Integer>> pair = new Pair<>("k", new ArrayList<>(List.of(1, 2)));
        List<Pair<Integer, Integer>> pairs = List.of(new Pair<>(1, 2), new Pair<>(3, 4));
        boxed = 1000;
        for (int[] step : steps) {
            seen[step[0]][step[1]] = true;
        }
        do { x--; } while (x > 0);
        return add.apply(1, 2) + times.apply(3, 4);
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(3));
    }
}
