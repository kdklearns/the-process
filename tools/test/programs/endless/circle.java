// limit, 300 steps of at most 300
// Round and round in a list
//
//   > n++;
//   node = (1)
//   n    = 99
//
//   1 → 2 → 3 → ↺ back to (1)
//   ^node
class Solution {
    int length(ListNode node) {
        int n = 0;
        while (node != null) {
            n++;
            node = node.next;
        }
        return n;
    }
}

class Test {
    public static void main(String[] args) {
        ListNode circle = ListNode.of(1, 2, 3);
        circle.next.next.next = circle;
        new Solution().length(circle);
    }
}
