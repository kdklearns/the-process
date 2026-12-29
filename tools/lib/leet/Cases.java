import java.io.ByteArrayOutputStream;
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.PrintStream;
import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Executable;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.lang.reflect.ParameterizedType;
import java.lang.reflect.Proxy;
import java.lang.reflect.Type;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.stream.Collectors;

/**
 * Runs a solution on the saved cases of its question, until one goes wrong.
 *
 * A case looks like on LeetCode: one input per line, then the answer after "= ". The values are
 * JSON, and the method decides what they become: [1,null,2] can be an array or a tree. If more
 * than one answer is right, "answer:" in the heading says which ones, see right().
 *
 * Arguments: the file with the cases, the class, and the methods LeetCode calls with how many
 * values they take: twoSum/2. The class has to be on the classpath. Prints the verdict as one
 * line of JSON, for cases.py.
 */
public final class Cases {
    private static final int SECONDS = 3;       // for one case, and they're small
    private static final int ALTOGETHER = 10;   // seconds for all of them
    private static final int LOOKS = 100;       // at a MountainArray, as on LeetCode
    private static final int FRAMES = 5;        // of a stack trace
    private static final int PRINTED = 10_000;  // bytes of your own output

    private final Class<?> solution;
    private final List<String> methods;
    private final List<String> lines;
    private String answer = "";

    /** The nodes that went in, to see if what comes out is a copy */
    private final Set<Object> originals = Collections.newSetFromMap(new IdentityHashMap<>());
    private final ByteArrayOutputStream printed = new ByteArrayOutputStream() {
        @Override
        public synchronized void write(byte[] bytes, int start, int length) {
            super.write(bytes, start, Math.max(0, Math.min(length, PRINTED - count)));
        }
    };

    /** The case that's running, since when, and for a class with several methods the call */
    private record Case(List<String> inputs, String expected, long start) {}
    private volatile Case now = new Case(List.of(), "", System.nanoTime());
    private volatile String call = "";
    private volatile long passed;
    private volatile String verdict;

    private Cases(String[] arguments) throws Exception {
        List<String> file = Files.readAllLines(Path.of(arguments[0]));
        int start = file.indexOf("cases:");
        for (String line : file.subList(0, start)) {
            answer = line.startsWith("answer:") ? line.substring(7).strip() : answer;
        }
        lines = file.subList(start + 1, file.size());
        solution = Class.forName(arguments[1], false, Cases.class.getClassLoader()); // its static code runs with the first case
        methods = List.of(arguments).subList(2, arguments.length);
    }

    public static void main(String[] arguments) throws Exception {
        PrintStream screen = new PrintStream(new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8);
        Cases cases = new Cases(arguments);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> // only your code can get here
                screen.println(cases.failed("Runtime Error", "error", "your code ended the program, with System.exit"))));
        screen.println(cases.verdict());
        Runtime.getRuntime().halt(0); // an endless loop can still be running
    }

    /** The solution runs in a thread of its own, so that this one can stop waiting for it. */
    private String verdict() throws InterruptedException {
        System.setOut(new PrintStream(printed, true, StandardCharsets.UTF_8));
        Thread thread = new Thread(null, () -> verdict = judge(), "your solution", 1 << 26); // 64 MB of stack, for deep recursion
        thread.setDaemon(true);
        thread.setUncaughtExceptionHandler((self, error) -> { }); // the verdict tells it
        thread.start();
        long end = System.nanoTime() + ALTOGETHER * 1_000_000_000L, left;
        while ((left = Math.min(now.start + SECONDS * 1_000_000_000L, end) - System.nanoTime()) > 0 && thread.isAlive()) {
            thread.join(left / 1_000_000 + 1);
        }
        if (verdict != null) {
            return verdict;
        }
        if (!thread.isAlive()) { // it left too little memory to even say what went wrong
            return failed("Memory Limit Exceeded", "error", "java.lang.OutOfMemoryError");
        }
        String limit = System.nanoTime() > end ? "all cases together took more than " + ALTOGETHER : "still running after " + SECONDS;
        return failed("Time Limit Exceeded", "error", explain(limit + " seconds", thread.getStackTrace()));
    }

    private String judge() {
        List<String> inputs = new ArrayList<>();
        for (String line : lines) {
            if (line.startsWith("= ")) {
                now = new Case(List.copyOf(inputs), line.substring(2), System.nanoTime());
                String problem = judge(now);
                if (!problem.isEmpty()) {
                    return problem;
                }
                passed++;
                inputs.clear();
            } else if (!line.isBlank()) {
                inputs.add(line);
            }
        }
        return json("result", "Passed", "passed", passed);
    }

    /** One case. Returns the verdict if it went wrong, else nothing. */
    private String judge(Case now) {
        List<Object> given;
        Object wanted, got;
        try {
            given = now.inputs.stream().map(Json::read).toList();
            wanted = Json.read(now.expected);
        } catch (RuntimeException e) {
            return json("result", "Damaged"); // the file, like after a merge conflict
        }
        printed.reset();
        call = "";
        try {
            got = run(given);
        } catch (Throwable e) {
            Throwable error = e instanceof InvocationTargetException || e instanceof ExceptionInInitializerError ? e.getCause() : e;
            return failed(error instanceof OutOfMemoryError ? "Memory Limit Exceeded" : "Runtime Error",
                    "error", explain(error.toString(), error.getStackTrace()));
        }
        if (right(got, wanted, given)) {
            return "";
        }
        call = isSequence(given) ? firstDifference(given, (List<?>) got, (List<?>) wanted) : "";
        return failed("Wrong Answer", "got", show(got));
    }

    /** What went wrong, and in which case */
    private String failed(String result, String detail, String text) {
        Case now = this.now;
        return json("result", result, detail, text, "passed", passed, "input", String.join("\n", now.inputs),
                "expected", now.expected, "call", call, "printed", printed.toString(StandardCharsets.UTF_8));
    }

    private static String json(Object... pairs) {
        StringJoiner json = new StringJoiner(",", "{", "}");
        for (int i = 0; i < pairs.length; i += 2) {
            json.add(show(pairs[i]) + ":" + show(pairs[i + 1]));
        }
        return json.toString();
    }

    /** An error as LeetCode shows it, with only the lines of the solution */
    private String explain(String error, StackTraceElement[] trace) {
        List<String> frames = Arrays.stream(trace).filter(frame -> (solution.getSimpleName() + ".java").equals(frame.getFileName()))
                .map(frame -> "\n  at line " + frame.getLineNumber() + ", " + frame.getClassName() + "." + frame.getMethodName())
                .toList();
        return error + String.join("", frames.subList(0, Math.min(FRAMES, frames.size())))
                + (frames.size() > FRAMES ? "\n  …" : "");
    }

    // --- calling the solution ----------------------------------------------------

    /** What the solution answers, as lists, numbers and strings */
    private Object run(List<Object> given) throws Exception {
        originals.clear();
        if (isSequence(given)) {
            return sequence((List<?>) given.get(0), (List<?>) given.get(1));
        }
        Object object = make(solution, List.of());
        if (methods.size() == 2) { // a codec: there, and back with another object
            Method there = method(methods.get(0)), back = method(methods.get(1));
            Object text = there.invoke(object, convert(there, given));
            return plain(back.invoke(make(solution, List.of()), text), back.getReturnType());
        }

        Method method = method(methods.get(0));
        List<Object> values = new ArrayList<>(given);
        Object extra = values.size() > method.getParameterCount() ? values.removeLast() : null;
        if (extra != null && solution.getSuperclass() != Object.class) {
            field(solution.getSuperclass(), "pick").set(null, number(extra)); // of GuessGame
        }
        Object[] arguments = convert(method, values);
        if (extra != null && solution.getSuperclass() == Object.class) {
            joinEnds(arguments[0], number(extra)); // Linked List Cycle
        }
        Object result = method.invoke(object, arguments);
        if (answer.endsWith("afterwards")) {
            return plain(arguments[0], method.getParameterTypes()[0]);
        }
        if (answer.startsWith("the first k")) {
            int k = (int) result, length = Array.getLength(arguments[0]);
            if (k < 0 || k > length) {
                throw new IllegalStateException("you returned " + k + ", but there are " + length + " numbers");
            }
            return ((List<?>) plain(arguments[0], int[].class)).subList(0, k);
        }
        if (answer.equals("a node with this value")) {
            return result == null ? null : plain(get(result, "val"), int.class);
        }
        if (answer.contains("search tree")) {
            return isSearchTree(result) ? plain(result, method.getReturnType()) : "this isn't a search tree";
        }
        return plain(result, method.getReturnType());
    }

    /** ["MyHashSet","add",...] and [[],[1],...] */
    private boolean isSequence(List<Object> given) {
        return given.size() == 2 && given.get(0) instanceof List<?> names && !names.isEmpty()
                && names.get(0).equals(solution.getSimpleName());
    }

    private List<Object> sequence(List<?> names, List<?> values) throws Exception {
        List<Object> answers = new ArrayList<>();
        Object object = null;
        for (int i = 0; i < names.size(); i++) {
            call = describe(names, values, i);
            List<?> given = (List<?>) values.get(i);
            if (i == 0) {
                object = make(solution, given);
                answers.add(null);
            } else {
                Method method = method(names.get(i) + "/" + given.size());
                answers.add(plain(method.invoke(object, convert(method, given)), method.getReturnType()));
            }
        }
        return answers;
    }

    private static String describe(List<?> names, List<?> values, int i) {
        String given = show(values.get(i));
        return names.get(i) + "(" + given.substring(1, given.length() - 1) + "), call " + (i + 1) + " of " + names.size();
    }

    private static String firstDifference(List<Object> given, List<?> got, List<?> wanted) {
        int i = 0;
        while (same(got.get(i), wanted.get(i))) {
            i++;
        }
        return describe((List<?>) given.get(0), (List<?>) given.get(1), i)
                + ": expected " + show(wanted.get(i)) + ", got " + show(got.get(i));
    }

    /** The method for twoSum/2. A helper of yours can have the same name. */
    private Method method(String wanted) throws NoSuchMethodException {
        Method method = Arrays.stream(solution.getDeclaredMethods())
                .filter(each -> !each.isSynthetic() && wanted.equals(each.getName() + "/" + each.getParameterCount()))
                .max(Comparator.comparing(each -> Modifier.isPublic(each.getModifiers())))
                .orElseThrow(() -> new NoSuchMethodException("LeetCode calls " + wanted.replace("/", " with ") + " values"));
        method.setAccessible(true);
        return method;
    }

    private Object make(Class<?> type, List<?> given) throws Exception {
        for (Constructor<?> constructor : type.getDeclaredConstructors()) {
            if (constructor.getParameterCount() == given.size()) {
                constructor.setAccessible(true);
                return constructor.newInstance(convert(constructor, given));
            }
        }
        throw new NoSuchMethodException("LeetCode calls new " + type.getSimpleName() + " with " + given.size() + " values");
    }

    // --- from JSON to what the solution wants ------------------------------------

    private Object[] convert(Executable method, List<?> given) throws Exception {
        Type[] types = method.getGenericParameterTypes();
        List<Object> values = new ArrayList<>(given);
        if (types.length == 2 && method.getParameterTypes()[1].getSimpleName().equals("MountainArray")) {
            Collections.reverse(values); // LeetCode writes them the other way round
        }
        Object[] converted = new Object[types.length];
        for (int i = 0; i < types.length; i++) {
            converted[i] = i > 0 && types[i].getTypeName().endsWith("TreeNode") && values.get(i) instanceof Long
                    ? find(converted[0], number(values.get(i))) // a node of the first tree
                    : to(values.get(i), types[i]);
        }
        return converted;
    }

    private Object to(Object value, Type type) throws Exception {
        if (type instanceof ParameterizedType list) { // List<List<Integer>>
            List<Object> values = new ArrayList<>();
            for (Object each : (List<?>) value) {
                values.add(to(each, list.getActualTypeArguments()[0]));
            }
            return values;
        }
        Class<?> wanted = (Class<?>) type;
        if (wanted.isArray()) {
            List<?> values = (List<?>) value;
            Object array = Array.newInstance(wanted.getComponentType(), values.size());
            for (int i = 0; i < values.size(); i++) {
                Array.set(array, i, to(values.get(i), wanted.getComponentType()));
            }
            return array;
        }
        return switch (wanted.getSimpleName()) {
            case "int", "Integer" -> number(value);
            case "double", "Double" -> ((Number) value).doubleValue();
            case "char", "Character" -> ((String) value).charAt(0);
            case "ListNode" -> list(wanted, (List<?>) value);
            case "TreeNode" -> tree(wanted, (List<?>) value);
            case "MountainArray" -> mountain(wanted, (List<?>) value);
            case "Node" -> has(wanted, "random") ? randomList(wanted, (List<?>) value) : graph(wanted, (List<?>) value);
            default -> value;
        };
    }

    private static int number(Object value) {
        return Math.toIntExact((Long) value);
    }

    private static Object node(Class<?> type, Object value) throws Exception {
        Constructor<?> constructor = type.getDeclaredConstructor(int.class);
        constructor.setAccessible(true);
        return constructor.newInstance(number(value));
    }

    private static Object list(Class<?> type, List<?> values) throws Exception {
        Object head = null;
        for (Object value : values.reversed()) {
            Object node = node(type, value);
            set(node, "next", head);
            head = node;
        }
        return head;
    }

    /** Lets the last node point back to the one at this position. For -1 it stays the last one. */
    private static void joinEnds(Object head, int position) throws Exception {
        Object target = null;
        int i = 0;
        for (Object node = head; node != null; node = get(node, "next")) {
            target = i++ == position ? node : target;
            if (get(node, "next") == null) {
                set(node, "next", target);
                return;
            }
        }
    }

    /** Row by row. null is no node, so it has no children in the next row either. */
    private static Object tree(Class<?> type, List<?> values) throws Exception {
        if (values.isEmpty()) {
            return null;
        }
        Object root = node(type, values.get(0));
        Deque<Object> parents = new ArrayDeque<>(List.of(root));
        for (int i = 1; i < values.size(); i++) {
            boolean left = i % 2 == 1;
            Object parent = left ? parents.element() : parents.remove();
            if (values.get(i) != null) {
                Object child = node(type, values.get(i));
                set(parent, left ? "left" : "right", child);
                parents.add(child);
            }
        }
        return root;
    }

    private static Object find(Object tree, int value) throws Exception {
        if (tree == null || get(tree, "val").equals(value)) {
            return tree;
        }
        Object left = find(get(tree, "left"), value);
        return left != null ? left : find(get(tree, "right"), value);
    }

    /** [[2],[1]]: node 1 is next to 2, and node 2 is next to 1 */
    private Object graph(Class<?> type, List<?> neighbours) throws Exception {
        List<Object> nodes = new ArrayList<>();
        for (long i = 1; i <= neighbours.size(); i++) {
            nodes.add(node(type, i));
        }
        for (int i = 0; i < nodes.size(); i++) {
            List<Object> beside = new ArrayList<>();
            for (Object other : (List<?>) neighbours.get(i)) {
                beside.add(nodes.get(number(other) - 1));
            }
            set(nodes.get(i), "neighbors", beside);
        }
        originals.addAll(nodes);
        return nodes.isEmpty() ? null : nodes.get(0);
    }

    /** [[7,null],[13,0]]: 7, and then 13 with a random pointer to the first node */
    private Object randomList(Class<?> type, List<?> pairs) throws Exception {
        List<Object> nodes = new ArrayList<>();
        for (Object pair : pairs) {
            nodes.add(node(type, ((List<?>) pair).get(0)));
        }
        for (int i = 0; i < nodes.size(); i++) {
            Object random = ((List<?>) pairs.get(i)).get(1);
            set(nodes.get(i), "next", i + 1 < nodes.size() ? nodes.get(i + 1) : null);
            set(nodes.get(i), "random", random == null ? null : nodes.get(number(random)));
        }
        originals.addAll(nodes);
        return nodes.isEmpty() ? null : nodes.get(0);
    }

    private static Object mountain(Class<?> type, List<?> heights) {
        int[] looks = new int[1];
        return Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, (self, method, given) -> {
            if (method.getName().equals("length")) {
                return heights.size();
            }
            if (++looks[0] > LOOKS) {
                throw new IllegalStateException("more than " + LOOKS + " calls to MountainArray.get");
            }
            return number(heights.get((int) given[0]));
        });
    }

    // --- from what the solution returned to lists, numbers and strings -----------

    private Object plain(Object value, Class<?> type) throws Exception {
        if (value == null) { // no node is an empty list or tree
            return type.getSimpleName().endsWith("Node") ? List.of() : null;
        }
        if (value instanceof Number number) {
            return number instanceof Double ? number : (Object) number.longValue();
        }
        if (value instanceof Character || value instanceof String) {
            return value.toString();
        }
        if (value instanceof Collection<?> all) {
            List<Object> values = new ArrayList<>();
            for (Object each : all) {
                values.add(plain(each, Object.class));
            }
            return values;
        }
        if (value.getClass().isArray()) {
            List<Object> values = new ArrayList<>();
            for (int i = 0; i < Array.getLength(value); i++) {
                values.add(plain(Array.get(value, i), type.getComponentType()));
            }
            return values;
        }
        if (has(value.getClass(), "left")) {
            return plainTree(value, List.of("left", "right"));
        }
        if (has(value.getClass(), "topLeft")) {
            return plainTree(value, List.of("topLeft", "topRight", "bottomLeft", "bottomRight"));
        }
        if (has(value.getClass(), "neighbors")) {
            return plainGraph(value);
        }
        return has(value.getClass(), "next") ? plainList(value) : value;
    }

    private Object plainList(Object head) throws Exception {
        List<Object> nodes = new ArrayList<>(), values = new ArrayList<>();
        Map<Object, Long> places = new IdentityHashMap<>();
        for (Object node = head; node != null; node = get(node, "next")) {
            if (originals.contains(node)) {
                return "this has a node of the original list";
            }
            if (places.putIfAbsent(node, (long) places.size()) != null) {
                values.add("and so on, in circles");
                return values;
            }
            nodes.add(node);
            values.add(plain(get(node, "val"), int.class));
        }
        if (!has(head.getClass(), "random")) {
            return values;
        }
        for (int i = 0; i < nodes.size(); i++) {
            Object random = get(nodes.get(i), "random");
            if (random != null && !places.containsKey(random)) {
                return "a random pointer goes to a node that isn't in the new list";
            }
            values.set(i, Arrays.asList(values.get(i), places.get(random)));
        }
        return values;
    }

    private Object plainTree(Object root, List<String> children) throws Exception {
        List<Object> values = new ArrayList<>();
        Set<Object> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        List<Object> row = Collections.singletonList(root);
        while (!row.isEmpty()) {
            List<Object> below = new ArrayList<>();
            for (Object node : row) {
                if (node == null) {
                    values.add(null);
                    continue;
                }
                if (!seen.add(node)) {
                    values.add("and so on, in circles");
                    return values;
                }
                for (String child : children) {
                    below.add(get(node, child));
                }
                if (children.size() == 2) {
                    values.add(plain(get(node, "val"), int.class));
                } else { // a quad tree. The value only matters for leaves
                    boolean leaf = (boolean) get(node, "isLeaf");
                    values.add(List.of(leaf ? 1L : 0L, !leaf || (boolean) get(node, "val") ? 1L : 0L));
                }
            }
            row = below;
        }
        while (values.getLast() == null) {
            values.removeLast();
        }
        return values;
    }

    private Object plainGraph(Object start) throws Exception {
        SortedMap<Object, Object> neighbours = new TreeMap<>();
        Set<Object> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        Deque<Object> next = new ArrayDeque<>(List.of(start));
        seen.add(start);
        while (!next.isEmpty()) {
            Object node = next.remove();
            if (originals.contains(node)) {
                return "this has a node of the original graph";
            }
            List<Object> beside = new ArrayList<>();
            for (Object other : (List<?>) get(node, "neighbors")) {
                beside.add(plain(get(other, "val"), int.class));
                if (seen.add(other)) {
                    next.add(other);
                }
            }
            if (neighbours.put(plain(get(node, "val"), int.class), beside) != null) {
                return "there are two nodes with " + get(node, "val");
            }
        }
        return new ArrayList<>(neighbours.values());
    }

    private static boolean has(Class<?> type, String field) {
        return Arrays.stream(type.getDeclaredFields()).anyMatch(each -> each.getName().equals(field));
    }

    private static Field field(Class<?> type, String name) throws NoSuchFieldException {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static Object get(Object node, String name) throws Exception {
        return field(node.getClass(), name).get(node);
    }

    private static void set(Object node, String name, Object value) throws Exception {
        field(node.getClass(), name).set(node, value);
    }

    // --- is it right? ------------------------------------------------------------

    /** The heading of a file has these after "answer:" */
    private boolean right(Object got, Object wanted, List<Object> given) {
        if (same(got, wanted)) {
            return true;
        }
        if (got == null || wanted.equals("") || wanted.equals(List.of())) {
            return false; // then there's no other answer
        }
        try {
            return isAnother(got, wanted, given);
        } catch (RuntimeException e) {
            return false; // it isn't even an answer, like a row that is null
        }
    }

    private boolean isAnother(Object got, Object wanted, List<Object> given) {
        return switch (answer) {
            case "any order", "the first k of nums, any order" -> same(sorted(got), sorted(wanted));
            case "any order inside" -> same(sortedInside(got), sortedInside(wanted));
            case "any order, also inside" -> same(sorted(sortedInside(got)), sorted(sortedInside(wanted)));
            case "any search tree with these values" -> same(numbers(got), numbers(wanted));
            case "any palindrome of that length" -> isPalindrome((String) got, (String) wanted, (String) given.get(0));
            case "any without equal neighbours" -> !hasRun((String) got, 2)
                    && same(letters((String) got), letters((String) wanted));
            case "any happy string of that length" -> isHappy((String) got, (String) wanted, given);
            case "any alphabet that fits" -> fits((String) got, (List<?>) given.get(0))
                    && same(letters((String) got), letters((String) wanted));
            case "any order that works" -> same(sorted(got), sorted(wanted)) && ((List<?>) given.get(1)).stream()
                    .map(List.class::cast).allMatch(pair -> isBefore((List<?>) got, pair.get(1), pair.get(0)));
            case "any matrix that fits" -> isMatrix((List<?>) got, given);
            default -> false;
        };
    }

    private static boolean same(Object one, Object other) {
        if (one instanceof Number a && other instanceof Number b) {
            return a.equals(b) || (a instanceof Double || b instanceof Double)
                    && Math.abs(a.doubleValue() - b.doubleValue()) <= 1e-5 * Math.max(1, Math.abs(b.doubleValue()));
        }
        if (!(one instanceof List<?> a && other instanceof List<?> b)) {
            return Objects.equals(one, other);
        }
        boolean same = a.size() == b.size();
        for (int i = 0; same && i < a.size(); i++) {
            same = same(a.get(i), b.get(i));
        }
        return same;
    }

    private static Object sorted(Object value) {
        return value instanceof List<?> all ? all.stream().sorted(Comparator.comparing(Cases::show)).toList() : value;
    }

    private static Object sortedInside(Object value) {
        return value instanceof List<?> all ? all.stream().map(Cases::sorted).toList() : value;
    }

    private static Object numbers(Object tree) {
        return tree instanceof List<?> all ? sorted(all.stream().filter(Objects::nonNull).toList()) : tree;
    }

    private static List<Integer> letters(String text) {
        return text.chars().sorted().boxed().toList();
    }

    private static boolean isPalindrome(String got, String wanted, String text) {
        return got.length() == wanted.length() && text.contains(got)
                && new StringBuilder(got).reverse().toString().equals(got);
    }

    /** aa is a run of 2 */
    private static boolean hasRun(String text, int length) {
        return text.matches(".*(.)\\1{" + (length - 1) + "}.*");
    }

    private static boolean isHappy(String got, String wanted, List<Object> given) {
        for (int i = 0; i < 3; i++) {
            char letter = "abc".charAt(i);
            if (got.chars().filter(c -> c == letter).count() > (Long) given.get(i)) {
                return false;
            }
        }
        return got.length() == wanted.length() && got.matches("[abc]*") && !hasRun(got, 3);
    }

    /** Are these words sorted in this alphabet? "abc" before "ab" can't be, and then the answer is "". */
    private static boolean fits(String alphabet, List<?> words) {
        for (int i = 1; i < words.size(); i++) {
            String first = (String) words.get(i - 1), second = (String) words.get(i);
            int at = 0;
            while (at < first.length() && at < second.length() && first.charAt(at) == second.charAt(at)) {
                at++;
            }
            if (at < first.length() && alphabet.indexOf(first.charAt(at)) > alphabet.indexOf(second.charAt(at))) {
                return false;
            }
        }
        return true;
    }

    private static boolean isBefore(List<?> all, Object first, Object second) {
        return all.indexOf(first) < all.indexOf(second);
    }

    /** k rows of k numbers: 1 to k once and otherwise 0, with each pair of conditions kept */
    private static boolean isMatrix(List<?> matrix, List<Object> given) {
        int k = number(given.get(0));
        List<Object> rows = new ArrayList<>(Collections.nCopies(k + 1, null)), columns = new ArrayList<>(rows);
        for (int row = 0; row < matrix.size(); row++) {
            List<?> values = (List<?>) matrix.get(row);
            for (int column = 0; column < values.size(); column++) {
                int value = number(values.get(column));
                if (value < 0 || value > k || values.size() != k || value > 0 && rows.get(value) != null) {
                    return false;
                }
                rows.set(value, row);
                columns.set(value, column);
            }
        }
        return matrix.size() == k && !rows.subList(1, k + 1).contains(null)
                && isSorted(rows, (List<?>) given.get(1)) && isSorted(columns, (List<?>) given.get(2));
    }

    private static boolean isSorted(List<Object> places, List<?> conditions) {
        return conditions.stream().map(List.class::cast).allMatch(pair ->
                (int) places.get(number(pair.get(0))) < (int) places.get(number(pair.get(1))));
    }

    /** From left to right the values go up. */
    private static boolean isSearchTree(Object root) throws Exception {
        Deque<Object> open = new ArrayDeque<>();
        long last = Long.MIN_VALUE;
        for (Object node = root; node != null || !open.isEmpty(); node = get(node, "right")) {
            for (; node != null; node = get(node, "left")) {
                open.push(node);
            }
            node = open.pop();
            int value = (int) get(node, "val");
            if (value <= last) {
                return false;
            }
            last = value;
        }
        return true;
    }

    // --- JSON --------------------------------------------------------------------

    /** A value the way LeetCode writes it */
    private static String show(Object value) {
        if (value instanceof List<?> all) {
            return all.stream().map(Cases::show).collect(Collectors.joining(",", "[", "]"));
        }
        if (value instanceof Double number) {
            return String.format(Locale.ROOT, "%.5f", number);
        }
        if (!(value instanceof String letters)) {
            return String.valueOf(value);
        }
        StringBuilder text = new StringBuilder("\"");
        for (char c : letters.toCharArray()) {
            switch (c) {
                case '"', '\\' -> text.append('\\').append(c);
                case '\n' -> text.append("\\n");
                default -> text.append(c < ' ' || Character.isSurrogate(c) ? "\\u%04x".formatted((int) c) : c);
            }
        }
        return text.append('"').toString();
    }

    /** Reads lists, strings, numbers, true, false and null */
    private static final class Json {
        private final String text;
        private int at;

        private Json(String text) {
            this.text = text;
        }

        static Object read(String text) {
            Json json = new Json(text);
            Object value = json.value();
            if (!text.substring(json.at).isBlank()) {
                throw new IllegalArgumentException(text);
            }
            return value;
        }

        private Object value() {
            if (next() == '"') {
                return string();
            }
            if (next() == '[') {
                List<Object> values = new ArrayList<>();
                at++;
                while (next() != ']') {
                    at += next() == ',' ? 1 : 0;
                    values.add(value());
                }
                at++;
                return values;
            }
            int start = at;
            while (at < text.length() && ",] ".indexOf(text.charAt(at)) < 0) {
                at++;
            }
            String word = text.substring(start, at);
            return switch (word) {
                case "null" -> null;
                case "true", "false" -> word.equals("true");
                default -> word.matches(".*[.eE].*") ? (Object) Double.valueOf(word) : (Object) Long.valueOf(word);
            };
        }

        /** The next character that isn't a space, which stays the next one */
        private char next() {
            while (text.charAt(at) == ' ') {
                at++;
            }
            return text.charAt(at);
        }

        private String string() {
            StringBuilder letters = new StringBuilder();
            while (text.charAt(++at) != '"') {
                char c = text.charAt(at);
                if (c != '\\') {
                    letters.append(c);
                    continue;
                }
                c = text.charAt(++at);
                switch (c) {
                    case 'n' -> letters.append('\n');
                    case 't' -> letters.append('\t');
                    case 'r' -> letters.append('\r');
                    case 'b' -> letters.append('\b');
                    case 'f' -> letters.append('\f');
                    case 'u' -> {
                        letters.append((char) Integer.parseInt(text.substring(at + 1, at + 5), 16));
                        at += 4;
                    }
                    default -> letters.append(c);
                }
            }
            at++;
            return letters.toString();
        }
    }
}
