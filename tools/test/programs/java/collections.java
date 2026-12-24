// finished, 24 steps
// Java's collections, read from their insides: none of their methods is called to show them.
//
//   > Object nothing = null;
//   ring    = [87, 88, 89]
//   many    = [89, 88, 87, 86, 85, 84, 83, 82, 81, 80, 79, 78, 77, 76, 75, 74, …
//   fixed   = [1, 2]
//   none    = []
//   linked  = ["a", "b"]
//   largest = [[3, 4], [1, 2]]
//   stack   = [4]
//   sorted  = {1, 2, 3}
//   ordered = {3, 1, 2}
//   groups  = {"a"=[1], "b"=[2, 3]}
//   counts  = {'x'=1}
//   ...
//   > Object nothing = null;
//   run   = Solution$1{}
//   text  = "x"
//   it    = ListItr
//   maybe = Optional
//   bits  = BitSet
class Solution {
    void fill() {
        Deque<Integer> ring = new ArrayDeque<>(4);
        for (int i = 0; i < 90; i++) { ring.addLast(i); if (i > 2) ring.pollFirst(); }
        Deque<Integer> many = new ArrayDeque<>();
        for (int i = 0; i < 90; i++) many.addFirst(i);
        List<Integer> fixed = Arrays.asList(1, 2), none = Arrays.asList();
        LinkedList<String> linked = new LinkedList<>(List.of("a", "b"));
        Queue<int[]> largest = new PriorityQueue<>((a, b) -> b[0] - a[0]);
        largest.add(new int[]{1, 2});
        largest.add(new int[]{3, 4});
        Stack<Integer> stack = new Stack<>();
        stack.push(4);
        Set<Integer> sorted = new TreeSet<>(List.of(3, 1, 2)), ordered = new LinkedHashSet<>(List.of(3, 1, 2));
        Map<String, List<Integer>> groups = new TreeMap<>(Map.of("a", List.of(1), "b", List.of(2, 3)));
        Map<Character, Integer> counts = new HashMap<>(Map.of('x', 1));
        Object nothing = null;
    }

    void others() {
        Runnable run = new Runnable() { public void run() { } };
        StringBuilder text = new StringBuilder("x");
        Iterator<Integer> it = List.of(1).iterator();
        Optional<Integer> maybe = Optional.of(3);
        BitSet bits = new BitSet();
        Object nothing = null;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().fill();
        new Solution().others();
    }
}
