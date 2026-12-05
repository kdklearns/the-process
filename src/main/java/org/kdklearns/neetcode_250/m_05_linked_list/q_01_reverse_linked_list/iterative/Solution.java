package org.kdklearns.neetcode_250.m_05_linked_list.q_01_reverse_linked_list.iterative;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

public class Solution {
    public ListNode reverseList(ListNode head) {
        ListNode current = head;
        ListNode prev = null;
        while (current != null) {
            ListNode tempNext = current.next;
            current.next = prev;
            prev = current;
            current = tempNext;
        }

        return prev;
    }
}