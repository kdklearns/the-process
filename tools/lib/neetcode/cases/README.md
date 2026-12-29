# The cases for `run -c`

One file for each question, with inputs the way LeetCode writes them and the answer after `= `.
You can paste the inputs into LeetCode's test box.

```text
Two Sum
input: nums, target
answer: any order          <- without this line, only exactly the answer in the file is right

class Solution { ... }     <- LeetCode's starter code: what gets called

cases:

[2,7,11,15]
9
= [0,1]
```

LeetCode's own examples come first, and then the smallest ones. `tools/lib/leet/Cases.java` runs them.

## Where they come from

LeetCode keeps its test cases private, so these are others:

- **Most** are from [LeetCodeDataset](https://huggingface.co/datasets/newfacade/LeetCodeDataset) by newfacade,
  under the Apache License 2.0, which is in `LICENSE`. They were changed: inputs that break a question's
  constraints were left out, and wrong or missing answers were corrected.
- **The rest** are LeetCode's examples and new ones, for questions with few or none.

Every answer was confirmed in a second way. There are no solutions in here.
