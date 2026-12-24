// finished, 7 steps
// List.of, Set.of and Map.of are other classes than ArrayList and HashMap, and small ones differ again.
// The order of three or more is another one every time.
//
//   list0   = []
//   list1   = [1]
//   list2   = [1, 2]
//   list3   = [1, 2, 3]
//   set0    = {}
//   set1    = {1}
//   ...
//   map0    = {}
//   map1    = {1=10}
//   ...
//   part    = [2, 3]
class Solution {
    void make() {
        List<Integer> list0 = List.of(), list1 = List.of(1), list2 = List.of(1, 2), list3 = List.of(1, 2, 3);
        Set<Integer> set0 = Set.of(), set1 = Set.of(1), set3 = Set.of(1, 2, 3);
        Map<Integer, Integer> map0 = Map.of(), map1 = Map.of(1, 10);
        Map<Character, Character> map3 = Map.of(')', '(', ']', '[', '}', '{');
        List<Integer> part = new ArrayList<>(List.of(1, 2, 3, 4)).subList(1, 3);
        Object nothing = null;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().make();
    }
}
