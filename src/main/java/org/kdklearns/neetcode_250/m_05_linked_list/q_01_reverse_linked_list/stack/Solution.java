package org.kdklearns.neetcode_250.m_05_linked_list.q_01_reverse_linked_list.stack;

import org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;

import java.util.ArrayDeque;
import java.util.Deque;

public class Solution {

    public ListNode reverseList(ListNode head) {
        Deque<Integer> stack = new ArrayDeque<>();
        populateStack(head, stack);

        ListNode mover = head;
        while (mover != null) {
            mover.val = stack.pop();
            mover = mover.next;
        }

        return head;
    }

    private void populateStack(ListNode mover, Deque<Integer> stack) {
        while (mover != null) {
            stack.push(mover.val);
            mover = mover.next;
        }
    }
}