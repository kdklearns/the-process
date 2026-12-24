// finished, 5 steps
// Nodes that point back up, and one that hangs in two places.
//
//     1‹root›
//   ┌─┘
//   2
//   ...
//   1‹root›
//   └─ L 2
//      └─ R ↺ (1)
//   ...
//   1‹root›
//   ├─ L 2
//   │  └─ R ↺ (1)
//   └─ R ↺ (2)
//   ...
//   root = null
class Solution {
    void tangle(TreeNode root) {
        root.left = new TreeNode(2);
        root.left.right = root;
        root.right = root.left;
        root = null;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().tangle(new TreeNode(1));
    }
}
