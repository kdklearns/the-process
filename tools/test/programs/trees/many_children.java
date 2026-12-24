// finished, 15 steps
// A list of children, which may be empty.
//
//   > return total;
//   Calls
//     sum((1))
//     sum((3))
//     sum((5))  ← here
//
//   node  = (5)
//   total = 5
//
//   1
//   ├─ 3
//   │  └─ 5‹node›
//   └─ 2
//   ...
//   > for (Node child : node.children) total += sum(child);
//   ↩ sum returned 2
//   node  = (1)
//   total = 9
//   child = (2)
//
//   1‹node›
//   ├─ 3
//   │  └─ 5
//   └─ 2‹child›
class Solution {
    int sum(Node node) {
        int total = node.val;
        for (Node child : node.children) total += sum(child);
        return total;
    }
}

class Node {
    int val;
    List<Node> children;

    Node(int val, Node... children) {
        this.val = val;
        this.children = List.of(children);
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().sum(new Node(1, new Node(3, new Node(5)), new Node(2))));
    }
}
