// finished, 12 steps
// Not a tree but a graph: every node has a list of neighbours.
//
//   node = (2)
//   seen = {(1)}
//
//   2‹node›: 1, 4
//   1: 2, 3
//   4: 4
//   3: 1
//   ...
//   node = (4)
//   seen = {(4)}
//
//   4‹node›: 4
class Solution {
    int go(Node node) {
        Set<Node> seen = new HashSet<>();
        while (seen.add(node)) {
            node = node.neighbors.get(0);
        }
        return seen.size();
    }
}

class Node {
    int val;
    List<Node> neighbors = new ArrayList<>();

    Node(int val) {
        this.val = val;
    }
}

class Test {
    public static void main(String[] args) {
        Node a = new Node(1), b = new Node(2), c = new Node(3), alone = new Node(4);
        a.neighbors.addAll(List.of(b, c));
        b.neighbors.addAll(List.of(a, alone));
        c.neighbors.add(a);
        alone.neighbors.add(alone);
        System.out.println(new Solution().go(a));
        System.out.println(new Solution().go(alone));
    }
}
