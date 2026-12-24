// finished, 401 steps
// Deep recursion that does end.
//
//   > int rest = count(node.next);
//   Calls
//     … 86 more
//     count((86))
//     count((87))
//     count((88))
//     count((89))
//     count((90))
//     count((91))  ← here
//   ...
//   > return rest + 1;
//   ↩ count returned 99
//   node = (0)
//   rest = 99
class Solution {
    int count(ListNode node) {
        if (node == null) return 0;
        int rest = count(node.next);
        return rest + 1;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().count(ListNode.of(IntStream.range(0, 100).toArray())));
    }
}
