// finished, 3 steps
// Four children with names of their own, two of them the same node.
//
//   leaf = (true)
//   root = (false)
//
//   false‹root›
//   ├─ topLeft true‹leaf›
//   ├─ topRight false
//   └─ bottomRight ↺ (true)
class Solution {
    Node build() {
        Node leaf = new Node(true, null, null, null, null);
        Node root = new Node(false, leaf, new Node(false, null, null, null, null), null, leaf);
        return root;
    }
}

class Node {
    boolean val;
    Node topLeft;
    Node topRight;
    Node bottomLeft;
    Node bottomRight;

    Node(boolean val, Node topLeft, Node topRight, Node bottomLeft, Node bottomRight) {
        this.val = val;
        this.topLeft = topLeft;
        this.topRight = topRight;
        this.bottomLeft = bottomLeft;
        this.bottomRight = bottomRight;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().build();
    }
}
