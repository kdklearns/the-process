// finished, 7 steps
// Nodes that also point at some other node, and a map from nodes to nodes.
//
//   7 → 13 → null
//   ^a  ^b
//     other: 7→null, 13→null
//   11 → null
//   ^c
//     other: 11→null
//   ...
//   pairs = {(7)=(11)}
//
//   7 → 13 → 11 → null
//   ^a  ^b   ^c
//     other: 7→null, 13→7, 11→11
class Solution {
    Node link(Node a, Node b, Node c) {
        Map<Node, Node> pairs = new HashMap<>();
        a.next = b;
        b.next = c;
        b.other = a;
        c.other = c;
        pairs.put(a, c);
        return a;
    }
}

class Node {
    int val;
    Node next;
    Node other;

    Node(int val) {
        this.val = val;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().link(new Node(7), new Node(13), new Node(11)).val);
    }
}
