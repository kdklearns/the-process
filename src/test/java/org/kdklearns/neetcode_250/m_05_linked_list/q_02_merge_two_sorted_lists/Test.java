package org.kdklearns.neetcode_250.m_05_linked_list.q_02_merge_two_sorted_lists;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;
import org.kdklearns.neetcode_250.m_05_linked_list.utils.Utils;

public class Test {
    public static void main(String[] args) {
        ListNode list1 = Utils.createLinkedList(new int[] {1, 2, 4});
        ListNode list2 = Utils.createLinkedList(new int[] {1, 3, 4});

        Solution solution = new Solution();
        Utils.printLinkedList(solution.mergeTwoLists(list1, list2));
    }


}