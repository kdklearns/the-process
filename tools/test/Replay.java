package replay;

import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.PrintStream;
import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import javax.tools.ToolProvider;

/**
 * Runs the judge of run -c (tools/lib/leet/Cases.java) many times in one go, for test_cases.py.
 *
 * Arguments: a folder with a package for each class to judge, and the folder for their classes,
 * which is on the classpath, just like the judge. In a package are its java files, a file "cases",
 * and "arguments" for the judge. This prints a line for each: its name, a tab, and the verdict.
 *
 * With a file "replay" it tests the judge itself on a real question, without solving it. Then the
 * class only calls answer() or call() in here. They check that every input arrives as it's written
 * in the file, and give the answer from the file, so everything has to pass. Then the same again
 * with a mistake in the last answer, which has to be found. This reads and builds all values in its
 * own way, so it can't share a mistake with the judge. If all is well, the line ends after the tab.
 */
public class Replay {
    static List<List<String>> cases;
    static int at, step;
    static boolean mistake;
    static String answer;

    public static void main(String[] arguments) throws Exception {
        PrintStream screen = new PrintStream(new FileOutputStream(FileDescriptor.out), true, "UTF-8");
        List<Path> packages;
        List<String> options = new ArrayList<>(List.of("--release", "21", "-proc:none", "-nowarn", "-encoding", "UTF-8",
                "-cp", System.getProperty("java.class.path"), "-d", arguments[1]));
        try (Stream<Path> files = Files.walk(Path.of(arguments[0]))) {
            files.map(Path::toString).filter(file -> file.endsWith(".java")).forEach(options::add);
        }
        if (ToolProvider.getSystemJavaCompiler().run(null, null, null, options.toArray(new String[0])) != 0) {
            System.exit(1);
        }
        try (Stream<Path> folders = Files.list(Path.of(arguments[0]))) {
            packages = folders.sorted().toList();
        }
        for (Path folder : packages) {
            screen.println(folder.getFileName() + "\t" + (Files.exists(folder.resolve("replay")) ? replay(folder) : judge(folder)));
        }
        System.exit(0); // some solutions leave a thread behind
    }

    /** What went wrong, or nothing */
    private static String replay(Path folder) throws Exception {
        read(folder + "/cases");
        for (boolean wrong : new boolean[]{false, true}) {
            at = step = 0;
            mistake = wrong;
            String verdict = judge(folder);
            int size = cases.size();
            String expected = wrong ? "\"result\":\"Wrong Answer\"" : "\"result\":\"Passed\"";
            if (!verdict.contains(expected) || !verdict.matches(".*\"passed\":" + (wrong ? size - 1 : size) + "[,}].*")) {
                return (wrong ? "didn't notice a mistake in the last of " : "didn't accept all of ") + size + ": " + verdict;
            }
        }
        return "";
    }

    private static String judge(Path folder) throws Exception {
        List<String> given = new ArrayList<>(List.of((folder.getFileName() + "." + Files.readString(folder.resolve("arguments"))).split(" ")));
        given.add(0, folder + "/cases");
        Constructor<?> make = Class.forName("Cases").getDeclaredConstructor(String[].class);
        make.setAccessible(true);
        Method verdict = Class.forName("Cases").getDeclaredMethod("verdict");
        verdict.setAccessible(true);
        return (String) verdict.invoke(make.newInstance((Object) given.toArray(new String[0])));
    }

    private static void read(String file) throws Exception {
        String text = Files.readString(Path.of(file));
        String heading = text.substring(0, text.indexOf("\ncases:\n"));
        answer = heading.lines().filter(line -> line.startsWith("answer: ")).map(line -> line.substring(8)).findFirst().orElse("");
        cases = Arrays.stream(text.substring(heading.length() + 8).strip().split("\n\n")).map(each -> List.of(each.split("\n"))).toList();
    }

    // --- what the classes call ---------------------------------------------------

    /** For a class with one method. The first value can also be changed in place. */
    public static Object answer(Class<?> type, Object... given) {
        try {
            List<String> now = cases.get(at++);
            for (int i = 0; i < given.length; i++) {
                String wanted = now.get(given.length > 1 && isMountain(given[1]) ? 1 - i : i), got = text(given[i], wanted, now);
                if (!same(parse(wanted), parse(got))) {
                    throw new IllegalStateException("input " + (i + 1) + " should be " + wanted + ", not " + got);
                }
            }
            Object value = parse(now.get(now.size() - 1).substring(2));
            value = mistake && at == cases.size() ? changed(value) : value;
            if (answer.endsWith("afterwards") || answer.startsWith("the first k")) {
                fill(given[0], (List<?>) value);
                return ((List<?>) value).size();
            }
            return answer.equals("a node with this value") ? node(given[0], value) : build(value, type);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    /** For a class with several methods, and its constructor */
    public static Object call(String name, Class<?> type, Object... given) throws Exception {
        List<String> now = cases.get(at);
        List<?> names = (List<?>) parse(now.get(0)), values = (List<?>) parse(now.get(1)), answers = (List<?>) parse(now.get(2).substring(2));
        String got = text(Arrays.asList(given), "", now);
        if (!names.get(step).equals(name) || !same(values.get(step), parse(got))) {
            throw new IllegalStateException("call " + (step + 1) + " should be " + names.get(step) + values.get(step) + ", not " + name + got);
        }
        int last = answers.size() - 1;
        while (answers.get(last) == null) {
            last--;
        }
        Object value = answers.get(step);
        value = mistake && at == cases.size() - 1 && step == last ? changed(value) : value;
        if (++step == names.size()) {
            step = 0;
            at++;
        }
        return build(value, type);
    }

    private static boolean isMountain(Object value) {
        return value != null && Arrays.stream(value.getClass().getInterfaces()).anyMatch(each -> each.getSimpleName().equals("MountainArray"));
    }

    // --- from the file to Java ---------------------------------------------------

    static Object build(Object value, Class<?> type) throws Exception {
        if (type == void.class || value == null) {
            return null;
        }
        if (type == int.class) {
            return ((Long) value).intValue();
        }
        if (type.isArray()) {
            List<?> all = (List<?>) value;
            Object array = Array.newInstance(type.getComponentType(), all.size());
            for (int i = 0; i < all.size(); i++) {
                Array.set(array, i, build(all.get(i), type.getComponentType()));
            }
            return array;
        }
        if (type.getSimpleName().endsWith("Node")) {
            return nodes((List<?>) value, type);
        }
        if (value instanceof List<?> all) {
            List<Object> list = new LinkedList<>(); // not the kind the judge itself uses
            for (Object each : all) {
                list.add(each instanceof Long number ? (Object) number.intValue() : build(each, List.class));
            }
            return list;
        }
        return value;
    }

    private static Object nodes(List<?> values, Class<?> type) throws Exception {
        if (values.isEmpty()) {
            return null;
        }
        List<Object> all = new ArrayList<>();
        boolean quad = has(type, "isLeaf"), random = has(type, "random"), graph = has(type, "neighbors");
        for (int i = 0; i < values.size(); i++) {
            Object value = graph ? (Object) (i + 1L) : random ? ((List<?>) values.get(i)).get(0) : values.get(i);
            if (value == null) {
                all.add(null);
                continue;
            }
            Constructor<?> make = quad ? type.getDeclaredConstructor(boolean.class, boolean.class) : type.getDeclaredConstructor(int.class);
            make.setAccessible(true);
            all.add(quad ? make.newInstance(((List<?>) value).get(1).equals(1L), ((List<?>) value).get(0).equals(1L))
                    : make.newInstance(((Long) value).intValue()));
        }
        String[] children = quad ? new String[]{"topLeft", "topRight", "bottomLeft", "bottomRight"} : new String[]{"left", "right"};
        int next = 1;
        for (int i = 0; i < all.size(); i++) {
            Object node = all.get(i);
            if (graph) {
                List<Object> beside = new ArrayList<>();
                ((List<?>) values.get(i)).forEach(number -> beside.add(all.get((int) (Long.parseLong(number.toString()) - 1))));
                field(type, "neighbors").set(node, beside);
            } else if (has(type, "next")) {
                field(type, "next").set(node, i + 1 < all.size() ? all.get(i + 1) : null);
                Object to = random ? ((List<?>) values.get(i)).get(1) : null;
                if (to != null) {
                    field(type, "random").set(node, all.get(((Long) to).intValue()));
                }
            } else if (node != null) {
                for (String child : children) {
                    field(type, child).set(node, next < all.size() ? all.get(next) : null);
                    next++;
                }
            }
        }
        return all.get(0);
    }

    private static Object node(Object tree, Object value) throws Exception {
        for (Object node : tree(tree)) {
            if (node != null && (mistake && at == cases.size() ? !value.equals(1L + (int) field(node, "val")) : value.equals((long) (int) field(node, "val")))) {
                return node;
            }
        }
        return null;
    }

    private static void fill(Object target, List<?> values) throws Exception {
        for (int i = 0; i < values.size(); i++) {
            if (!target.getClass().isArray()) {
                field(target.getClass(), "val").set(target, ((Long) values.get(i)).intValue());
                target = field(target, "next");
            } else if (values.get(i) instanceof List<?> row) {
                fill(Array.get(target, i), row);
            } else if (target instanceof char[] letters) {
                letters[i] = values.get(i).toString().charAt(0);
            } else {
                Array.setInt(target, i, ((Long) values.get(i)).intValue());
            }
        }
    }

    /** Another answer, that is certainly wrong */
    private static Object changed(Object value) {
        if (value instanceof List<?> all) {
            List<Object> other = new ArrayList<>(all);
            int last = other.size() - 1;
            while (last >= 0 && other.get(last) == null) {
                last--;
            }
            if (last < 0) {
                other.add(1L);
            } else {
                other.set(last, changed(other.get(last)));
            }
            return other;
        }
        return value instanceof Boolean yes ? (Object) !yes : value instanceof Double number ? (Object) (number + 0.5)
                : value instanceof Long number ? (Object) (number + 1) : answer.endsWith("afterwards") ? "?" : value + "x";
    }

    // --- from Java to the file ---------------------------------------------------

    /** Nothing can be an empty list or tree, so for that the file has to say so too. */
    static String text(Object value, String wanted, List<String> now) throws Exception {
        if (value == null) {
            return wanted.equals("[]") ? "[]" : "null";
        }
        if (value instanceof String || value instanceof Character) {
            return "\"" + value.toString().chars().mapToObj(c -> String.format("\\u%04x", c)).collect(Collectors.joining()) + "\"";
        }
        List<String> parts = new ArrayList<>();
        if (value.getClass().isArray()) {
            for (int i = 0; i < Array.getLength(value); i++) {
                parts.add(text(Array.get(value, i), elements(wanted, i), now));
            }
        } else if (value instanceof List<?> all) {
            for (Object each : all) {
                parts.add(text(each, "", now));
            }
        } else if (isMountain(value)) {
            Method length = value.getClass().getMethod("length"), get = value.getClass().getMethod("get", int.class);
            length.setAccessible(true);
            get.setAccessible(true);
            int size = (int) length.invoke(value);
            for (int i = 0; i < size; i++) {
                if (size > 100) { // more looks than it allows
                    return now.get(0);
                }
                parts.add(get.invoke(value, i).toString());
            }
        } else if (has(value.getClass(), "neighbors")) {
            return graph(value);
        } else if (has(value.getClass(), "next")) {
            return list(value, now);
        } else if (has(value.getClass(), "left")) {
            return wanted.matches("-?\\d+") ? "" + field(value, "val") : treeText(value); // p and q are nodes, written as their value
        } else {
            return value.toString();
        }
        return "[" + String.join(",", parts) + "]";
    }

    /** For a list of linked lists: what the file says about one of them */
    private static String elements(String wanted, int i) {
        return wanted.startsWith("[[") && parse(wanted) instanceof List<?> all && all.get(i) instanceof List<?> one && one.isEmpty() ? "[]" : "";
    }

    private static List<Object> tree(Object root) throws Exception {
        List<Object> all = new ArrayList<>(Arrays.asList(root));
        for (int i = 0; i < all.size(); i++) {
            if (all.get(i) != null) {
                all.add(field(all.get(i), "left"));
                all.add(field(all.get(i), "right"));
            }
        }
        return all;
    }

    private static String treeText(Object root) throws Exception {
        List<String> values = new ArrayList<>();
        for (Object node : tree(root)) {
            values.add(node == null ? "null" : "" + field(node, "val"));
        }
        while (values.get(values.size() - 1).equals("null")) {
            values.remove(values.size() - 1);
        }
        return "[" + String.join(",", values) + "]";
    }

    /** For a list that goes in circles, the position it goes back to is checked too. */
    private static String list(Object head, List<String> now) throws Exception {
        List<Object> nodes = new ArrayList<>();
        Object node = head;
        for (; node != null && index(nodes, node) < 0; node = field(node, "next")) {
            nodes.add(node);
        }
        if (now.size() == 3 && answer.isEmpty() && now.get(2).matches("= (true|false)") && index(nodes, node) != Integer.parseInt(now.get(1))) {
            return "a list that goes back to " + index(nodes, node);
        }
        List<String> values = new ArrayList<>();
        for (Object each : nodes) {
            int random = has(each.getClass(), "random") ? index(nodes, field(each, "random")) : -2;
            values.add(random == -2 ? "" + field(each, "val") : "[" + field(each, "val") + "," + (random < 0 ? null : random) + "]");
        }
        return "[" + String.join(",", values) + "]";
    }

    private static int index(List<Object> all, Object one) {
        for (int i = 0; i < all.size(); i++) {
            if (all.get(i) == one) {
                return i;
            }
        }
        return -1;
    }

    private static String graph(Object start) throws Exception {
        SortedMap<Integer, String> lists = new TreeMap<>();
        List<Object> all = new ArrayList<>(List.of(start));
        for (int i = 0; i < all.size(); i++) {
            List<String> beside = new ArrayList<>();
            for (Object other : (List<?>) field(all.get(i), "neighbors")) {
                beside.add("" + field(other, "val"));
                if (index(all, other) < 0) {
                    all.add(other);
                }
            }
            lists.put((int) field(all.get(i), "val"), "[" + String.join(",", beside) + "]");
        }
        return "[" + String.join(",", lists.values()) + "]";
    }

    private static boolean has(Class<?> type, String name) {
        try {
            return type.getDeclaredField(name) != null;
        } catch (NoSuchFieldException e) {
            return false;
        }
    }

    private static Field field(Class<?> type, String name) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static Object field(Object node, String name) throws Exception {
        return field(node.getClass(), name).get(node);
    }

    // --- JSON, read in its own way -----------------------------------------------

    /** Splits it at commas that aren't inside brackets or quotes, over and over. */
    static Object parse(String text) {
        text = text.strip();
        if (text.startsWith("[")) {
            List<Object> all = new ArrayList<>();
            int depth = 0, start = 1;
            boolean quoted = false;
            for (int i = 1; i < text.length(); i++) {
                char c = text.charAt(i);
                if (quoted || c == '"') {
                    quoted = quoted ? c != '"' : true;
                    i += c == '\\' ? 1 : 0;
                } else if (depth == 0 && (c == ',' || c == ']')) {
                    if (!text.substring(start, i).isBlank()) {
                        all.add(parse(text.substring(start, i)));
                    }
                    start = i + 1;
                } else {
                    depth += c == '[' ? 1 : c == ']' ? -1 : 0;
                }
            }
            return all;
        }
        if (text.startsWith("\"")) {
            StringBuilder letters = new StringBuilder();
            for (int i = 1; i < text.length() - 1; i++) {
                char c = text.charAt(i);
                if (c == '\\') {
                    c = text.charAt(++i);
                    if (c == 'u') {
                        c = (char) Integer.parseInt(text.substring(i + 1, i + 5), 16);
                        i += 4;
                    } else if ("btnfr".indexOf(c) >= 0) {
                        c = "\b\t\n\f\r".charAt("btnfr".indexOf(c));
                    }
                }
                letters.append(c);
            }
            return letters.toString();
        }
        return text.equals("null") ? null : text.equals("true") || text.equals("false") ? (Object) text.equals("true")
                : text.contains(".") || text.contains("E") ? (Object) Double.valueOf(text) : (Object) Long.valueOf(text);
    }

    private static boolean same(Object one, Object other) {
        if (one instanceof List<?> a && other instanceof List<?> b) {
            return a.size() == b.size() && java.util.stream.IntStream.range(0, a.size()).allMatch(i -> same(a.get(i), b.get(i)));
        }
        return one instanceof Number a && other instanceof Number b ? a.doubleValue() == b.doubleValue() : Objects.equals(one, other);
    }
}
