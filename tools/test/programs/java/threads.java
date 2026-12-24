// finished, 4 steps
// Only the first thread that reaches the solution is recorded. The others still run.
//
//   > total += n;
//   n     = 1
//   total = 0
//
//   > }
//   n     = 1
//   total = 1
class Solution {
    int total = 0;

    synchronized void add(int n) {
        total += n;
    }
}

class Test {
    public static void main(String[] args) throws Exception {
        Solution solution = new Solution();
        solution.add(1);
        Thread[] threads = new Thread[4];
        for (int i = 0; i < 4; i++) {
            int n = i;
            threads[i] = new Thread(() -> solution.add(n));
            threads[i].start();
        }
        for (Thread thread : threads) thread.join();
        System.out.println(solution.total);
    }
}
