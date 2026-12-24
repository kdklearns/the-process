package org.kdklearns.neetcode_250.m_05_linked_list.q_02_merge_two_sorted_lists.revise;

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
class _2026_12_23_Revision {
    public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
        // edge case
        if (list1 == null) {
            return list2;
        } else if (list2 == null) {
            return list1;
        }

       // An extra meausre, to avoid the null head pointer check each time while looping
       ListNode head = null;
       if (list1.val <= list2.val) {
           head = list1;
           list1 = list1.next;
       } else {
           head = list2;
           list2 = list2.next;
       }

       // our dynamic mover node
       ListNode tail = head;

       while (list1 != null && list2 != null) {
           if (list1.val <= list2.val) {
                tail.next = list1;
                list1 = list1.next;
           } else {
                tail.next = list2;
                list2 = list2.next;
           }

           // moving the tail itself
           tail = tail.next;
       }

       tail.next = list1 != null ? list1 : (list2 != null ? list2 : null);

       return head;
    }
}
