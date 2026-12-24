// finished, 9 steps
// Several variables on one list: two on the same node, and one that runs off the end.
//
//   > beyond = last.next;
//   head   = (1)
//   first  = (1)
//   last   = (2)
//   beyond = (1)
//
//   1 → 2 → 3 → null
//   ^head,first,beyond
//       ^last
//   ...
//   > while (last.next != null) {
//   head   = (1)
//   first  = (1)
//   last   = (3)
//   beyond = null
//
//   1 → 2 → 3 → null
//   ^head,first
//           ^last
class Solution {
    int walk(ListNode head) {
        ListNode first = head, last = head, beyond = head;
        while (last.next != null) {
            last = last.next;
            beyond = last.next;
        }
        return last.val;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().walk(ListNode.of(1, 2, 3)));
    }
}
