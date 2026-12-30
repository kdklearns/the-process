# Attempts: Encode and Decode Strings

| # | When             | What   | Code    | Result          | Cases   | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|-----------------|---------|-----------|------------------|--------------------|
| 6 | 2026-11-04 18:10 | submit | website | ✓ Accepted      | 316/316 |           | 10 ms, beats 34% | 47.2 MB, beats 18% |
| 5 | 2026-11-04 17:47 | submit | website | ✗ Runtime Error | 116/316 |           |                  |                    |
| 4 | 2026-11-04 17:18 | submit | website | ✓ Accepted      | 316/316 |           | 14 ms, beats 20% | 47 MB, beats 49%   |
| 3 | 2026-11-04 13:57 | submit | website | ✓ Accepted      | 316/316 |           | 24 ms, beats 7%  | 47.3 MB, beats 15% |
| 2 | 2026-11-04 13:31 | submit | website | ✗ Wrong Answer  | 307/316 |           |                  |                    |
| 1 | 2026-11-04 13:05 | submit | website | ✗ Wrong Answer  | 305/316 |           |                  |                    |

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189341838/)

```text
Runtime: 10 ms, beats 34%

     █
     █
     █▂
    ▃██
▁▁ ▁███▄▃▅▇▅▃▃▅▃▂▃▂▁▁▁▁▁▁▁ ▁▁▁ ▁▁
0 ms                         32 ms
          ▲ you
```

> `YEET!` Easily the most exciting problem for today. Learned about different strategies including chunking!

## 5: Runtime Error

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189330024/)

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 47 out of bounds for length 47
            at line 29, Codec.decode
            at line 57, Solution.CodecDriver
Line 29:  sb.append(split[i]);
Input:    dummy_input = ["63/Rc","h","BmI3FS~J9#vmk","7uBZ?7*/","24h+X","O "]
Expected: ["63/Rc","h","BmI3FS~J9#vmk","7uBZ?7*/","24h+X","O "]
```

**What fixed it**

```diff
 public class Codec {

     // Encodes a list of strings to a single string.
     public String encode(List<String> strs) {
         StringBuilder encoded = new StringBuilder();
         for (String str: strs) {
             int len = str.length();
             StringBuilder sb = new StringBuilder();
             sb.append(len);
             sb.append("#");
             sb.append(str);
             encoded.append(sb);
         }
         return encoded.toString();
     }

     // Decodes a single string to a list of strings.
     public List<String> decode(String s) {
         List<String> answer = new ArrayList<>();
-        char[] split = s.toCharArray();
         int i = 0;
-        while (i < split.length) {
-            char c = split[i];
-            int len = c - '0';
-            i += 2;
-            int adjustedLen = i + len;
-            StringBuilder sb = new StringBuilder();
-            while (i < adjustedLen) {
-                sb.append(split[i]);
-                i++;
-            }
-            answer.add(sb.toString());
+        while (i < s.length()) {
+            int delim = s.indexOf("#");
+            int length = Integer.parseInt(s.substring(i, delim));
+            String word = s.substring(delim + 1, delim + 1 + length);
+            answer.add(word);
+            s = s.substring(delim + 1 + length);
         }
         return answer;
     }
 }

 // Your Codec object will be instantiated and called as such:
 // Codec codec = new Codec();
 // codec.decode(codec.encode(strs));
```

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189316336/)

```text
Runtime: 14 ms, beats 20%

     █
     █
     █▂
    ▃██
▁▁ ▁███▄▃▅▇▅▃▃▅▃▂▃▂▁▁▁▁▁▁▁ ▁▁▁ ▁▁
0 ms                         32 ms
              ▲ you
```

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189207806/)

```text
Runtime: 24 ms, beats 7%

     █
     █
     █▂
    ▃██
▁▁ ▁███▄▃▅▇▅▃▃▅▃▂▃▂▁▁▁▁▁▁▁ ▁▁▁ ▁▁
0 ms                         32 ms
                        ▲ you
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189195582/)

```text
Input:    dummy_input = ["i",""]
Expected: ["i",""]
Got:      ["i"]
```

**What fixed it**

```diff
 public class Codec {

     private int lenEmpty = 0;
     private boolean allEmpty = false;

     // Encodes a list of strings to a single string.
     public String encode(List<String> strs) {
         StringBuilder encoded = new StringBuilder();
-        int empty = 0;
         for (int i = 0; i < strs.size(); i++) {
             if (strs.get(i).equals("")) {
-                empty++;
+                encoded.append("☕️");
+            } else {
+                encoded.append(strs.get(i));
             }
-            encoded.append(strs.get(i));
             encoded.append(i != strs.size() - 1 ? "🔥" : "");
         }

-        if (strs.size() == empty) {
-            lenEmpty = empty;
-            allEmpty = true;
-        }
         return encoded.toString();
     }

     // Decodes a single string to a list of strings.
     public List<String> decode(String s) {
-        if (allEmpty) {
             List<String> answer = new ArrayList<>();
-            for (int i = 0; i < lenEmpty; i++) {
-                answer.add("");
+        String[] split = s.split("🔥");
+        for (int i = 0; i < split.length; i++) {
+            String str = split[i];
+            answer.add(str.equals("☕️") ? "" : str);
             }
             return answer;
-        }
-        return new ArrayList<String>(Arrays.asList(s.split("🔥")));
     }
 }

 // Your Codec object will be instantiated and called as such:
 // Codec codec = new Codec();
 // codec.decode(codec.encode(strs));
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/encode-and-decode-strings/submissions/2189182564/)

```text
Input:    dummy_input = ["",""]
Expected: ["",""]
Got:      []
```

**What you changed next**

```diff
 public class Codec {
+    private int lenEmpty = 0;
+    private boolean allEmpty = false;

     // Encodes a list of strings to a single string.
     public String encode(List<String> strs) {
         StringBuilder encoded = new StringBuilder();
+        int empty = 0;
         for (int i = 0; i < strs.size(); i++) {
+            if (strs.get(i).equals("")) {
+                empty++;
+            }
             encoded.append(strs.get(i));
             encoded.append(i != strs.size() - 1 ? "🔥" : "");
+        }
+        if (strs.size() == empty) {
+            lenEmpty = empty;
+            allEmpty = true;
         }
         return encoded.toString();
     }

     // Decodes a single string to a list of strings.
     public List<String> decode(String s) {
+        if (allEmpty) {
+            List<String> answer = new ArrayList<>();
+            for (int i = 0; i < lenEmpty; i++) {
+                answer.add("");
+            }
+            return answer;
+        }
         return new ArrayList<String>(Arrays.asList(s.split("🔥")));
     }
 }
@@ 4 unchanged lines @@
```
