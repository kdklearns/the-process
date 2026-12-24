// finished, 9 steps
// Nodes that know their parent. What is above a node is not drawn, only what hangs below it.
//
//   node  = (6)
//   count = 0
//
//   6‹node›
//   ...
//   node  = (3)
//   count = 2
//
//      3‹node›
//     ┌┴─┐
//     5  1
//   ┌─┘
//   6
class Solution {
    int above(Node node) {
        int count = 0;
        while (node.parent != null) {
            node = node.parent;
            count++;
        }
        return count;
    }
}

class Node {
    int val;
    Node left;
    Node right;
    Node parent;

    Node(int val, Node left, Node right) {
        this.val = val;
        this.left = left;
        this.right = right;
        if (left != null) left.parent = this;
        if (right != null) right.parent = this;
    }
}

class Test {
    public static void main(String[] args) {
        Node lowest = new Node(6, null, null);
        new Node(3, new Node(5, lowest, null), new Node(1, null, null));
        System.out.println(new Solution().above(lowest));
    }
}
