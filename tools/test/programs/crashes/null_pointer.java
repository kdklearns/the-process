// crashed, 6 steps
// The crash is a step too. What was printed before it stays visible.
//
//   > while (node.val < 5) {
//   node = null
//
//   > while (node.val < 5) {
//   ✗ NullPointerException: Cannot read field "val" because "node" is null
//   node = null
class Solution {
    int find(ListNode node) {
        while (node.val < 5) {
            node = node.next;
        }
        return node.val;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println("before");
        new Solution().find(ListNode.of(1, 2));
        System.out.println("never");
    }
}
