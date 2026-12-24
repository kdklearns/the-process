// finished, 8 steps
// Two rows of nodes, linked to the right and downwards.
//
//   > head = new Node(-1, null, head);
//   val  = 1
//   head = (-1)
//
//   -1 → 1 → null
//   ^head
//     down: -1→null, 1→null
//   ...
//   > head = new Node(-1, null, head);
//   val  = 2
//   head = (-1)
//
//   -1 → 2 → null
//   ^head
//     down: -1→-1, 2→null
class Solution {
    static class Node {
        int val;
        Node next, down;

        Node(int val, Node next, Node down) {
            this.val = val;
            this.next = next;
            this.down = down;
        }
    }

    Node head = new Node(-1, null, null);

    void add(int val) {
        head.next = new Node(val, head.next, null);
        head = new Node(-1, null, head);
    }
}

class Test {
    public static void main(String[] args) {
        Solution solution = new Solution();
        solution.add(1);
        solution.add(2);
    }
}
