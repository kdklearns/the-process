package org.kdklearns.neetcode_250.m_05_linked_list.utils;

public class Utils {

    public static ListNode createLinkedList(int[] arr) {
        ListNode head = new ListNode();
        ListNode current = head;

        for (int j : arr) {
            current.next = new ListNode(j);
            current = current.next;
        }

        return head.next;
    }

    public static void printLinkedList(ListNode head) {
        StringBuilder sb = new StringBuilder();
        sb.append("[ head \u2192 ");
        while (head != null) {
            sb.append(head.val);
            sb.append(head.next != null ? " \u2192 " : "");
            head = head.next;
        }
        sb.append(" ]");

        System.out.println(sb);
    }
}
