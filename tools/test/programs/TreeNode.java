class TreeNode {
    int val;
    TreeNode left;
    TreeNode right;

    TreeNode(int val) {
        this.val = val;
    }

    TreeNode(int val, TreeNode left, TreeNode right) {
        this.val = val;
        this.left = left;
        this.right = right;
    }

    /** The numbers from..to, with the middle one on top of each half */
    static TreeNode full(int from, int to) {
        if (from > to) {
            return null;
        }
        int middle = (from + to) / 2;
        return new TreeNode(middle, full(from, middle - 1), full(middle + 1, to));
    }
}
