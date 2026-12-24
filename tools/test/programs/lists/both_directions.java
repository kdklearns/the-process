// finished, 11 steps
// Nodes with prev and next, a key and a value, between two fixed ends.
//
//   0=0 → 0=0 → null
//   ^head ^tail
//   ...
//   0=0 ⇄ 0=0 → null
//   ^head ^tail
//   ...
//   > head.next = node;
//   key   = 7
//   value = 70
//   node  = (7=70)
//   head  = (0=0)
//   tail  = (0=0)
//
//   7=70 → 0=0 → null
//   ^node  ^tail
//   0=0 → (0=0) above
//   ^head
//   ...
//   0=0 ⇄ 7=70 ⇄ 0=0 → null
//   ^head ^node  ^tail
class Solution {
    class Node {
        int key, value;
        Node prev, next;

        Node(int key, int value) {
            this.key = key;
            this.value = value;
        }
    }

    private final Node head = new Node(0, 0), tail = new Node(0, 0);

    Solution() {
        head.next = tail;
        tail.prev = head;
    }

    void add(int key, int value) {
        Node node = new Node(key, value);
        node.prev = head;
        node.next = tail;
        head.next = node;
        tail.prev = node;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().add(7, 70);
    }
}
