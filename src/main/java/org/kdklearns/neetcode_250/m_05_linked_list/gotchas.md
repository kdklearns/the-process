# Gotchas

**You can't do `this = this.next` for a Linked List** <br>
```java
class Node <T> {
    T data;
    Node<T> next;
    
    // Constructor and stuff...
    
    public next() {
        // NOT ALLOWED
        this = this.next;
    }
}
```
&rarr; Why ? Becuase `this` is not a variable. It's a fixed reference to the object that method was called on. <br>
&rarr; Java won't let you point it to anything else. Nope, not happening