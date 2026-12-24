// finished, 3 steps
// Two lists that end in the same nodes.
//
//   one = (4)
//   two = (5)
//   a   = (8)
//   b   = (8)
//
//   4 → 8 → 9 → null
//   ^one
//       ^a,b
//   5 → 6 → (8) above
//   ^two
class Solution {
    int go(ListNode one, ListNode two) {
        ListNode a = one.next;
        ListNode b = two.next.next;
        return a == b ? a.val : -1;
    }
}

class Test {
    public static void main(String[] args) {
        ListNode end = ListNode.of(8, 9), one = ListNode.of(4), two = ListNode.of(5, 6);
        one.next = end;
        two.next.next = end;
        System.out.println(new Solution().go(one, two));
    }
}
