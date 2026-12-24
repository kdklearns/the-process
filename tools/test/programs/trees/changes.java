// finished, 5 steps
// A tree that is cut up and put together in another way. The numbers have different widths.
//
//     100‹root›
//    ┌─┴──┐
//   -20   3
//    └─┐
//      7
//   ...
//   100‹root›
//    └─┐
//      3
//
//   -20‹cut›
//    └─┐
//      7
//   ...
//   100‹root›
//    └─┐
//      3
//      └─┐
//       -20‹cut›
//       ┌┴─┐
//       5  7
class Solution {
    TreeNode change(TreeNode root) {
        TreeNode cut = root.left;
        root.left = null;
        root.right.right = cut;
        cut.left = new TreeNode(5);
        return root;
    }
}

class Test {
    public static void main(String[] args) {
        TreeNode left = new TreeNode(-20, null, new TreeNode(7));
        new Solution().change(new TreeNode(100, left, new TreeNode(3)));
    }
}
