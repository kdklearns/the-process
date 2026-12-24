package org.kdklearns.neetcode_250.m_05_linked_list.q_01_reverse_linked_list.revise;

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
    public ListNode reverseList(ListNode head) {
        ListNode tail = head;
        ListNode prev = null;

        while (tail != null) {
            ListNode nextNode = tail.next;
            tail.next = prev;
            prev = tail;
            tail = nextNode;
        }

        return prev;
    }
}
