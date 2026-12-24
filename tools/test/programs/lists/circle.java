// finished, 17 steps
// The last node points back into the list, a node points at itself, and there's no list at all.
//
//   > return at == null ? 0 : at.val;
//   head = (3)
//   at   = (0)
//
//   3 → 2 → 0 → -4 → ↺ back to (2)
//   ^head   ^at
//   ...
//   > at = at.next;
//   head = (1)
//   at   = (1)
//   i    = 0
//
//   1 → ↺ back to (1)
//   ^head,at
//   ...
//   > return at == null ? 0 : at.val;
//   head = null
//   at   = null
class Solution {
    int third(ListNode head) {
        ListNode at = head;
        for (int i = 0; i < 2 && at != null; i++) {
            at = at.next;
        }
        return at == null ? 0 : at.val;
    }
}

class Test {
    public static void main(String[] args) {
        ListNode circle = ListNode.of(3, 2, 0, -4);
        circle.next.next.next.next = circle.next;
        ListNode alone = new ListNode(1);
        alone.next = alone;
        System.out.println(new Solution().third(circle));
        System.out.println(new Solution().third(alone));
        System.out.println(new Solution().third(null));
    }
}
