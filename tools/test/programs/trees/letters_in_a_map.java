// finished, 17 steps
// A map from letters to children
//
//   at   = (•)
//   root = (•)
//
//   •‹at,root›
//   ├─ 'x' •
//   └─ 'y' •
//   ...
//   at   = (✓)
//   root = (•)
//
//   •‹root›
//   ├─ 'x' •
//   └─ 'y' ✓‹at›
//      └─ 'z' •
class Solution {
    static class Letter {
        Map<Character, Letter> children = new HashMap<>();
        boolean end;
    }

    Letter root = new Letter();

    void grow() {
        Letter at = root;
        at.children.put('x', new Letter());
        at.children.put('y', new Letter());
        at = at.children.get('y');
        at.children.put('z', new Letter());
        at.end = true;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().grow();
    }
}
