package org.kdklearns.neetcode_250.m_05_linked_list.q_02_merge_two_sorted_lists;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

/**
 * Definition for singly-linked list.
 * public class ListNode {
 *     int val;
 *     ListNode next;
 *     ListNode() {}
 *     ListNode(int val) { this.val = val; }
 *     ListNode(int val, ListNode next) { this.val = val; this.next = next; }
 * }
 */
class Solution {
    public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
        // Dummy Node
        ListNode head = new ListNode();
        ListNode merged = head;

        // merging until either exhausts
        while (list1 != null && list2 != null) {
            if (list1.val <= list2.val) {
                merged.next = list1;
                list1 = list1.next;
            } else {
                merged.next = list2;
                list2 = list2.next;
            }
            merged = merged.next;
        }

        // merging the remaning nodes
        merged.next = list1 != null ? list1 : list2;
        
        return head.next;
    }
}