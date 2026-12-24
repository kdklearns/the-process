// finished, 17 steps
// Nodes inside an array, a queue, a list and a map. There, every node is shown with what follows it.
//
//   > PriorityQueue<ListNode> smallest = new PriorityQueue<>((a, b) -> a.val - b.val);
//   Calls
//     … 5 more
//     collect([4→5, null, 1→3])
//     lambda in collect((1), (4))  ← here
//
//   a = (1)
//   b = (4)
//
//   1 → 3 → null
//   ^a
//   4 → 5 → null
//   ^b
//   ...
//   > return kept.val;
//   lists    = [4→5, null, 1→3]
//   smallest = [4→5]
//   all      = [4→5, null, 1→3]
//   byValue  = {6=(4)}
//   kept     = (1)
//
//   1 → 3 → null
//   ^kept
class Solution {
    int collect(ListNode[] lists) {
        PriorityQueue<ListNode> smallest = new PriorityQueue<>((a, b) -> a.val - b.val);
        List<ListNode> all = new ArrayList<>();
        Map<Integer, ListNode> byValue = new HashMap<>();
        for (ListNode list : lists) {
            if (list != null) smallest.add(list);
            all.add(list);
        }
        byValue.put(6, lists[0]);
        ListNode kept = smallest.poll();
        return kept.val;
    }
}

class Test {
    public static void main(String[] args) {
        ListNode[] lists = {ListNode.of(4, 5), null, ListNode.of(1, 3)};
        System.out.println(new Solution().collect(lists));
    }
}
