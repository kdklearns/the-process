"""The project the tests work on, instead of yours.

Paths start with main/ or test/, for src/main/java/org/kdklearns and src/test/java/org/kdklearns.
Every .java file gets its package line from its path. The order is the order in which the files
were made, one a day, so Merge Two Sorted Lists was started last and `next` is Linked List Cycle.

No spoilers: this code only looks like solutions. It compiles, and does something else.
"""

ARRAYS = "main/neetcode_250/m_01_arrays_and_hashing"
POINTERS = "main/neetcode_250/m_02_two_pointers"
LISTS = "main/neetcode_250/m_05_linked_list"

EXAMPLE = {
    # --- packages of your own ---
    "main/Main.java": """
public class Main {
    public static void main(String[] args) {
        System.out.println("hello");
    }
}
""",
    "main/data_structures/hashmap/using_arraylist/MyHashMap.java": "public class MyHashMap {\n    int size = 0;\n}\n",
    "main/data_structures/linked_list/singly_linked_list/MyLinkedList.java": """
public class MyLinkedList {
    int size = 0;

    void add(int value) {
        size++;
    }
}
""",
    "test/data_structures/linked_list/singly_linked_list/Test.java": """
public class Test {
    public static void main(String[] args) {
        MyLinkedList list = new MyLinkedList();
        list.add(1);
        System.out.println("size " + list.size);
    }
}
""",
    # --- a question without a Test.java ---
    f"{ARRAYS}/q_04_two_sum/problem.md": "# Two Sum\n\nThe statement of Two Sum.\n",
    f"{ARRAYS}/q_04_two_sum/Solution.java": """
import java.util.HashMap;
import java.util.Map;

public class Solution {
    public int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> seen = new HashMap<>();
        seen.put(target, nums.length);
        return nums;
    }
}
""",
    # --- LeetCode doesn't call every class Solution ---
    f"{ARRAYS}/q_09_design_hashset/problem.md": "# Design HashSet\n\nThe statement of Design HashSet.\n",
    f"{ARRAYS}/q_09_design_hashset/MyHashSet.java": "public class MyHashSet {\n    int size = 0;\n}\n",
    f"{ARRAYS}/q_10_design_hashmap/problem.md": "# Design HashMap\n\nThe statement of Design HashMap.\n",
    f"{ARRAYS}/q_10_design_hashmap/MyHashMap.java": "public class MyHashMap {\n    int size = 0;\n}\n",
    # --- a solution and a variant, each with its own test ---
    f"{POINTERS}/q_02_valid_palindrome/problem.md": "# Valid Palindrome\n\nThe statement of Valid Palindrome.\n",
    f"{POINTERS}/q_02_valid_palindrome/Solution.java": """
public class Solution {
    public boolean isPalindrome(String s) {
        return s.isEmpty();
    }
}
""",
    f"{POINTERS}/q_02_valid_palindrome/constant_space/Solution.java": """
public class Solution {
    public boolean isPalindrome(String s) {
        return !s.isEmpty();
    }
}
""",
    "test/neetcode_250/m_02_two_pointers/q_02_valid_palindrome/Test.java": """
public class Test {
    public static void main(String[] args) {
        System.out.println("own test: " + new Solution().isPalindrome("abc"));
    }
}
""",
    "test/neetcode_250/m_02_two_pointers/q_02_valid_palindrome/constant_space/Test.java": """
public class Test {
    public static void main(String[] args) {
        System.out.println("constant space test: " + new Solution().isPalindrome("abc"));
    }
}
""",
    # --- one solution, one test ---
    f"{POINTERS}/q_07_two_sum_ii_input_array_is_sorted/problem.md": "# Two Sum II\n\nThe statement of Two Sum II.\n",
    f"{POINTERS}/q_07_two_sum_ii_input_array_is_sorted/Solution.java": """
public class Solution {
    public int[] twoSum(int[] numbers, int target) {
        int last = numbers.length;
        return new int[]{last, target};
    }
}
""",
    "test/neetcode_250/m_02_two_pointers/q_07_two_sum_ii_input_array_is_sorted/Test.java": """
import java.util.Arrays;

public class Test {
    public static void main(String[] args) {
        System.out.println(Arrays.toString(new Solution().twoSum(new int[]{2, 7, 11}, 9)));
    }
}
""",
    # --- a statement with a picture, and only variants ---
    f"{POINTERS}/q_13_trapping_rain_water/problem.md": """# Trapping Rain Water

The statement of Trapping Rain Water.

![rain](https://assets.example/rain.png)

The text below the picture.
""",
    f"{POINTERS}/q_13_trapping_rain_water/extra_space/Solution.java": """
public class Solution {
    public int trap(int[] height) {
        return height.length;
    }
}
""",
    f"{POINTERS}/q_13_trapping_rain_water/two_pointers/Solution.java": """
public class Solution {
    public int trap(int[] height) {
        return -height.length;
    }
}
""",
    # --- classes that a module shares ---
    f"{LISTS}/utils/ListNode.java": """
public class ListNode {
    public int val;
    public ListNode next;

    public ListNode(int val, ListNode next) {
        this.val = val;
        this.next = next;
    }
}
""",
    f"{LISTS}/utils/Utils.java": """
public class Utils {
    public static ListNode list(int... values) {
        ListNode head = null;
        for (int i = values.length - 1; i >= 0; i--) {
            head = new ListNode(values[i], head);
        }
        return head;
    }
}
""",
    # --- two variants, one of them with a test, and two revisions ---
    f"{LISTS}/q_01_reverse_linked_list/problem.md": "# Reverse Linked List\n\nThe statement of Reverse Linked List.\n",
    f"{LISTS}/q_01_reverse_linked_list/iterative/Solution.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

public class Solution {
    public ListNode reverseList(ListNode head) {
        ListNode last = head;
        while (last.next != null) {
            last = last.next;
        }
        return last;
    }
}
""",
    "test/neetcode_250/m_05_linked_list/q_01_reverse_linked_list/iterative/Test.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;
import org.kdklearns.neetcode_250.m_05_linked_list.utils.Utils;

public class Test {
    public static void main(String[] args) {
        ListNode answer = new Solution().reverseList(Utils.list(1, 2, 3, 4, 5));
        System.out.println("answer: " + answer.val);
    }
}
""",
    f"{LISTS}/q_01_reverse_linked_list/stack/Solution.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

public class Solution {
    public ListNode reverseList(ListNode head) {
        return head;
    }
}
""",
    f"{LISTS}/q_01_reverse_linked_list/revise/2026_01_01_Revision.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

class _2026_01_01_Revision {
    public ListNode reverseList(ListNode head) {
        ListNode first = head;
        return first;
    }
}
""",
    f"{LISTS}/q_01_reverse_linked_list/revise/2026_02_02_Revision.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

class _2026_02_02_Revision {
    public ListNode reverseList(ListNode head) {
        ListNode second = head.next;
        return second;
    }
}
""",
    # --- the last one that was started ---
    f"{LISTS}/q_02_merge_two_sorted_lists/problem.md": "# Merge Two Sorted Lists\n\nThe statement of Merge Two Sorted Lists.\n",
    f"{LISTS}/q_02_merge_two_sorted_lists/Solution.java": """
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

public class Solution {
    public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
        return list1;
    }
}
""",
}
