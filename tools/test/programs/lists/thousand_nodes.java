// finished, 3 steps
// Far too long to show, so only the part around the variables is.
//
//   head = (100000)
//   at   = (100025)
//
//   100000 → 100001 → 100002 → 100003 → 100004 → 100005 → 100006 → 100007
//   ^head
//     → 100008 → 100009 → 100010 → 100011 → …13 more… → 100025
//                                                       ^at
//     → …122 more… → 100148 → 100149 → …
class Solution {
    int walk(ListNode head) {
        ListNode at = head;
        for (int i = 0; i < 25; i++) at = at.next;
        return at.val;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().walk(ListNode.of(IntStream.range(100_000, 101_000).toArray())));
    }
}
