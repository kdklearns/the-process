// stuck, 1 step
// Java's own code goes on forever, so no line of the solution comes after this one.
//
//   > IntStream.generate("yes"::length).filter(Character::isLetter).findFirst();
class Solution {
    void go() {
        IntStream.generate("yes"::length).filter(Character::isLetter).findFirst();
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().go();
    }
}
