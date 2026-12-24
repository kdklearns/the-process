package org.kdklearns.neetcode_250.m_05_linked_list.q_01_reverse_linked_list.iterative;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.Utils;
import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

public class Test {
    static void main() {
        ListNode head = new ListNode(1);
        ListNode mover = head;

        ListNode tail = new ListNode(2);
        mover.next = tail;
        mover = tail;
        
        tail = new ListNode(3);
        mover.next = tail;
        mover = tail;

        tail = new ListNode(4);
        mover.next = tail;
        mover = tail;

        tail = new ListNode(5);
        mover.next = tail;

        // Actual run
        Solution solution = new Solution();
        Utils.printLinkedList(solution.reverseList(head));
    }
}
