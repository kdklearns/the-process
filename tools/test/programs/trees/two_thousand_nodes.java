// finished, 56 steps
// Too big to draw all of it
//
//   path = [(1000), (500), (250), (125), (62), (31), (15), (7), (3), (1)]
//   at   = (1)
//
//                        1000‹root›
//             ┌────────────┴────────────┐
//            500                      1500
//       ┌─────┴─────┐            ┌──────┴──────┐
//      250         750         1250          1750
//    ┌──┴──┐     ┌──┴──┐      ┌──┴───┐      ┌──┴───┐
//   125…  375…  625…  875…  1125…  1375…  1625…  1875…
//
//   1‹at›
//   └─┐
//     2
class Solution {
    int walk(TreeNode root) {
        Queue<TreeNode> path = new LinkedList<>();
        TreeNode at = root;
        while (at != null) {
            path.add(at);
            at = at.left;
        }
        return path.size();
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().walk(TreeNode.full(1, 100)));
        System.out.println(new Solution().walk(TreeNode.full(1, 2000)));
    }
}
