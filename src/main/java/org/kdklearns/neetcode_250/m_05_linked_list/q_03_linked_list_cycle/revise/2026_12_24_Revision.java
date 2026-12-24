package org.kdklearns.neetcode_250.m_05_linked_list.q_03_linked_list_cycle.revise;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

/**
 * Definition for singly-linked list.
 * class ListNode {
 *     int val;
 *     ListNode next;
 *     ListNode(int x) {
 *         val = x;
 *         next = null;
 *     }
 * }
 */
class _2026_12_24_Revision {
    public boolean hasCycle(ListNode head) {
        // edge case
        if (head == null) {
            return false;
        }

        ListNode fast = head.next;        
        ListNode slow = head;

        while (fast != null) {
            if (fast == slow) {
                return true;
            }
            fast = fast.next;
            if (fast != null) {
                fast = fast.next;
            }
            slow = slow.next;
        }

        return false;
    }
}
