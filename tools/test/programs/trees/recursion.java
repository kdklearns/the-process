// finished, 50 steps
// The calls so far, what the last one returned, and the whole tree with this call's node marked.
//
//   > return left + right + node.val;
//   ↩ sum returned 3
//   Calls
//     sum((4))
//     sum((2))  ← here
//
//   node  = (2)
//   left  = 1
//   right = 3
//
//         4
//    ┌────┴────┐
//    2‹node›   6
//   ┌┴─┐      ┌┴─┐
//   1  3      5  7
//   ...
//   > int right = sum(node.right);
//   ↩ sum returned 6
//   node = (4)
//   left = 6
//
//       4‹node›
//    ┌──┴──┐
//    2     6
//   ┌┴─┐  ┌┴─┐
//   1  3  5  7
//   ...
//     sum(null)  ← here
//
//   node = null
class Solution {
    int sum(TreeNode node) {
        if (node == null) return 0;
        int left = sum(node.left);
        int right = sum(node.right);
        return left + right + node.val;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().sum(TreeNode.full(1, 7)));
    }
}
