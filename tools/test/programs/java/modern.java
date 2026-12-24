// finished, 27 steps
// Enums, records, sealed types, patterns, lambdas, streams, and an exception that is caught
//
//   > return plusOne.apply(area) + names.size();
//   numbers = [3, 1, 2]
//   pair    = Pair{a=1, b="x"}
//   color   = BLUE
//   shape   = Square{side=4}
//   area    = 17
//   names   = ["n3", "n2"]
//   plusOne = λ
//   nothing = null
//   plain   = Object
//   half    = 0.5
//   big     = 1099511627776
//
//   > Function<Integer, Integer> plusOne = x -> x + 1;
//   Calls
//     … 1 more
//     go([3, 1, 2])
//     lambda in go(17)  ← here
//
//   x = 17
class Solution {
    enum Color { RED, BLUE }
    record Pair(int a, String b) { }
    sealed interface Shape permits Square, Circle { }
    record Square(int side) implements Shape { }
    record Circle(int radius) implements Shape { }

    static int calls;

    int go(List<Integer> numbers) {
        calls++;
        var pair = new Pair(1, "x");
        Color color = Color.BLUE;
        Shape shape = new Square(4);
        int area = switch (shape) {
            case Square s -> s.side() * s.side();
            case Circle c -> 3 * c.radius();
        };
        List<String> names = numbers.stream().filter(x -> x > 1).map(x -> "n" + x).toList();
        Function<Integer, Integer> plusOne = x -> x + 1;
        Object nothing = null, plain = new Object();
        double half = 0.5;
        long big = 1L << 40;
        try {
            Integer.parseInt("nope");
        } catch (NumberFormatException e) {
            area++;
        }
        return plusOne.apply(area) + names.size();
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(Arrays.asList(3, 1, 2)));
    }
}
