import com.sun.jdi.*;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Turns values inside the paused program into text: variables, arrays with their
 * index variables, linked lists, trees and graphs.
 *
 * It reads fields directly and never calls a method of the program (not even
 * toString), so looking at something can't change it.
 */
final class Painter {
    /** identity is compared with the previous step to find changes; null = don't. */
    record Line(String text, String identity) { }

    private static final int ITEMS = 60;   // of a collection
    private static final int NODES = 150;  // of a list, tree or graph
    private static final int ROWS = 40;    // of a drawing

    private final int width;
    private final Map<ReferenceType, Optional<Shape>> shapes = new HashMap<>();
    private final Map<ReferenceType, String> families = new HashMap<>();
    private final Map<ReferenceType, Map<String, Field>> fields = new HashMap<>();
    /** Every question to the program costs a round trip, so ask once per object and step. */
    private final Map<Long, Map<Field, Value>> memory = new ConcurrentHashMap<>();
    private final Map<Long, ObjectReference> used = new HashMap<>();
    private final Map<Long, String> constants = new HashMap<>(); // Integer and friends never change
    private final Map<String, Pointers> pointers = new HashMap<>();

    Painter(int width) {
        this.width = Math.max(30, width);
    }

    /**
     * The program has moved on, so read its objects again. Mostly the same ones
     * as last time: asking for those all at once saves a lot of waiting.
     */
    void begin() {
        memory.clear();
        if (used.size() > 8) {
            used.values().parallelStream().forEach(o -> {
                try {
                    memory.put(o.uniqueID(), fieldsOf(o));
                } catch (ObjectCollectedException e) {
                    // the program has dropped it
                }
            });
        }
        used.clear();
        if (constants.size() > 20_000) {
            constants.clear();
        }
    }

    // --- the panel -------------------------------------------------------------

    void paint(Map<String, Value> variables, List<Value> outer, String code, List<Line> lines) {
        Pointers uses = pointers.computeIfAbsent(code, Pointers::new);
        int pad = variables.keySet().stream().mapToInt(String::length).max().orElse(0);
        for (var variable : variables.entrySet()) {
            String name = variable.getKey() + " ".repeat(Math.min(16, pad) - Math.min(16, variable.getKey().length()));
            variable(variable.getKey(), name + " = ", variable.getValue(), variables, uses, lines);
        }

        Map<Long, List<String>> labels = new HashMap<>();
        List<ObjectReference> nodes = new ArrayList<>();
        variables.forEach((name, value) -> {
            if (value instanceof ObjectReference o && isNode(o)) {
                labels.computeIfAbsent(o.uniqueID(), id -> new ArrayList<>()).add(name);
                nodes.add(o);
            }
        });
        for (Value value : outer) { // e.g. the whole tree, while inside a subtree
            if (value instanceof ObjectReference o && isNode(o)) {
                nodes.add(o);
            }
        }
        for (Kind kind : Kind.values()) {
            List<ObjectReference> these = nodes.stream().filter(n -> shape(n).kind == kind).toList();
            if (these.isEmpty()) {
                continue;
            }
            List<Line> drawing = new ArrayList<>();
            switch (kind) {
                case LIST -> lists(these, labels, drawing);
                case TREE, MANY -> trees(these, labels, drawing);
                case GRAPH -> graph(these, labels, drawing);
            }
            lines.add(new Line("", null));
            lines.addAll(drawing.size() <= ROWS ? drawing : drawing.subList(0, ROWS));
            if (drawing.size() > ROWS) {
                lines.add(new Line("…", null));
            }
        }
    }

    private void variable(String name, String prefix, Value value, Map<String, Value> variables,
                          Pointers uses, List<Line> lines) {
        Map<Integer, List<String>> marks = new TreeMap<>();
        for (String index : uses.of(name)) {
            if (variables.get(index) instanceof IntegerValue i) {
                marks.computeIfAbsent(i.value(), k -> new ArrayList<>()).add(index);
            }
        }
        Cells cells = null;
        String open = "[", close = "]", between = ", ";
        if (value instanceof StringReference s && !marks.isEmpty() && s.value().chars().allMatch(c -> c >= ' ')) {
            String text = s.value();
            cells = window(text.length(), marks, (from, to) ->
                    text.substring(from, to).chars().mapToObj(c -> String.valueOf((char) c)).toList());
            open = close = "\"";
            between = "";
        } else if (value instanceof ArrayReference array) {
            if (grid(name, prefix, array, uses.gridOf(name), variables, lines)) {
                return;
            }
            cells = window(array.length(), marks, (from, to) -> texts(array, from, to));
        } else if (value instanceof ObjectReference o && family(o).equals("java.util.ArrayList") && !marks.isEmpty()
                && get(o, "elementData") instanceof ArrayReference array) {
            cells = window(number(o, "size"), marks, (from, to) -> texts(array, from, to));
        }
        if (cells == null) {
            String text = show(value);
            lines.add(new Line(fit(prefix + text), name + "=" + text));
            return;
        }
        cells(name, prefix + open, cells, between, close, marks, lines);
    }

    /** Part of a long row of values: texts holds the ones from offset on. */
    private record Cells(List<String> texts, int offset, int size) { }

    private interface Range { List<String> read(int from, int to); }

    private List<String> texts(ArrayReference array, int from, int to) {
        return from >= to ? List.of() : array.getValues(from, to - from).stream().map(v -> show(v, 2)).toList();
    }

    /** Reads no more cells than fit on the line, starting near the first pointer. */
    private Cells window(int size, Map<Integer, List<String>> marks, Range range) {
        int first = marks.keySet().stream().filter(i -> i >= 0 && i < size).findFirst().orElse(0);
        int from = size <= width || first < width / 6 ? 0 : first - 2;
        return new Cells(range.read(from, Math.min(size, from + width)), from, size);
    }

    /** One line of cells, with ^names under the ones that index variables point at. */
    private void cells(String name, String prefix, Cells cells, String between, String close,
                       Map<Integer, List<String>> marks, List<Line> lines) {
        List<String> texts = cells.texts;
        int start = 0, total = prefix.length() + close.length() - between.length();
        for (String text : texts) {
            total += text.length() + between.length();
        }
        if (cells.offset == 0 && total > width) { // few but wide cells
            int first = marks.keySet().stream().filter(i -> i >= 0 && i < texts.size()).findFirst().orElse(0);
            int before = prefix.length();
            for (String text : texts.subList(0, first)) {
                before += text.length() + between.length();
            }
            start = before < width / 2 ? 0 : Math.max(0, first - 2);
        }
        StringBuilder line = new StringBuilder(prefix);
        if (cells.offset + start > 0) {
            line.append("… ");
        }
        Labels row = new Labels();
        int i = start;
        for (; i < texts.size(); i++) {
            int index = cells.offset + i;
            boolean last = index == cells.size - 1;
            if (line.length() + texts.get(i).length() + (last ? close.length() : 9) > width && i > start) {
                break;
            }
            if (marks.containsKey(index)) {
                row.mark(line.length(), String.join(",", marks.get(index)));
            }
            line.append(texts.get(i)).append(last ? "" : between);
        }
        int rest = cells.size - cells.offset - i;
        line.append(rest > 0 ? "… +" + rest : close);
        lines.add(new Line(fit(line.toString()), name + "=" + texts));
        row.write(lines);
    }

    /** A 2-D array as rows. The cell at [r][c] gets brackets. */
    private boolean grid(String name, String prefix, ArrayReference array, List<String[]> indexes,
                         Map<String, Value> variables, List<Line> lines) {
        List<Value> rows = array.length() == 0 ? List.of() : array.getValues(0, Math.min(array.length(), ROWS));
        if (rows.isEmpty() || !rows.stream().allMatch(r -> r instanceof ArrayReference)) {
            return false;
        }
        String inline = prefix + show(array);
        Set<List<Integer>> marked = new HashSet<>();
        for (String[] pair : indexes) {
            if (variables.get(pair[0]) instanceof IntegerValue r && variables.get(pair[1]) instanceof IntegerValue c) {
                marked.add(List.of(r.value(), c.value()));
            }
        }
        if (marked.isEmpty() && indexes.isEmpty() && inline.length() <= width) {
            return false;
        }
        List<List<String>> cells = new ArrayList<>();
        int widest = 1;
        for (Value row : rows) {
            ArrayReference line = (ArrayReference) row;
            List<String> texts = new ArrayList<>();
            for (Value value : line.length() == 0 ? List.<Value>of() : line.getValues(0, Math.min(line.length(), width))) {
                texts.add(value instanceof CharValue c && c.value() >= ' ' ? String.valueOf(c.value()) : show(value, 2));
                widest = Math.max(widest, texts.get(texts.size() - 1).length());
            }
            cells.add(texts);
        }
        lines.add(new Line(prefix.stripTrailing(), null));
        for (int r = 0; r < cells.size(); r++) {
            StringBuilder text = new StringBuilder("  "), plain = new StringBuilder(name).append(r);
            for (int c = 0; c < cells.get(r).size(); c++) {
                String cell = " ".repeat(widest - cells.get(r).get(c).length()) + cells.get(r).get(c);
                boolean here = marked.contains(List.of(r, c));
                text.append(here ? "[" : " ").append(cell).append(here ? "]" : " ");
                plain.append(' ').append(cell);
            }
            lines.add(new Line(fit(text.toString()), plain.toString()));
        }
        if (array.length() > ROWS) {
            lines.add(new Line("  … +" + (array.length() - ROWS) + " rows", null));
        }
        return true;
    }

    /** Which variables index which array, read from the source: nums[left], s.charAt(i) */
    private static final class Pointers {
        private static final String INDEX = "\\s*(\\w+)\\s*(?:[+-]\\s*\\d+\\s*)?";
        private static final Pattern ONE =
                Pattern.compile("\\b(\\w+)\\s*(?:\\[" + INDEX + "]|\\.(?:charAt|get)\\(" + INDEX + "\\))");
        private static final Pattern TWO =
                Pattern.compile("\\b(\\w+)\\s*\\[" + INDEX + "]\\s*\\[" + INDEX + "]");
        private final Map<String, Set<String>> one = new HashMap<>();
        private final Map<String, List<String[]>> two = new HashMap<>();

        Pointers(String code) {
            code = code.replaceAll("(?s)/\\*.*?\\*/|//[^\\n]*", "");
            for (Matcher m = ONE.matcher(code); m.find(); ) {
                one.computeIfAbsent(m.group(1), k -> new LinkedHashSet<>())
                        .add(m.group(2) != null ? m.group(2) : m.group(3));
            }
            for (Matcher m = TWO.matcher(code); m.find(); ) {
                two.computeIfAbsent(m.group(1), k -> new ArrayList<>()).add(new String[] {m.group(2), m.group(3)});
            }
        }

        Set<String> of(String array) {
            return one.getOrDefault(array, Set.of());
        }

        List<String[]> gridOf(String array) {
            return two.getOrDefault(array, List.of());
        }
    }

    /** Names under a line of text: ^head   ^slow,fast */
    private final class Labels {
        private final List<Integer> columns = new ArrayList<>();
        private final List<String> names = new ArrayList<>();

        void mark(int column, String name) {
            columns.add(column);
            names.add("^" + name);
        }

        void write(List<Line> lines) {
            List<StringBuilder> rows = new ArrayList<>();
            for (int i = 0; i < names.size(); i++) {
                int column = columns.get(i);
                StringBuilder row = rows.stream().filter(r -> r.length() < column || column == 0 && r.isEmpty())
                        .findFirst().orElse(null);
                if (row == null) {
                    rows.add(row = new StringBuilder());
                }
                row.append(" ".repeat(column - row.length())).append(names.get(i));
            }
            rows.forEach(row -> lines.add(new Line(fit(row.toString()), null)));
        }
    }

    // --- values as text ----------------------------------------------------------

    String show(Value value) {
        return show(value, 0);
    }

    /** For "returned ...": a list with all its nodes. */
    String result(Value value) {
        begin();
        return fit(show(value, 1));
    }

    /** Short enough for a list of arguments. */
    String brief(Value value) {
        String text = value instanceof ObjectReference o && isNode(o) ? "(" + valueOf(o) + ")" : show(value, 1);
        return text.length() <= 24 ? text : text.substring(0, 23) + "…";
    }

    private String show(Value value, int depth) {
        if (value == null) {
            return "null";
        } else if (value instanceof CharValue c) {
            return "'" + escape(String.valueOf(c.value())) + "'";
        }
        if (!(value instanceof ObjectReference o)) {
            return value.toString();
        }
        if (o instanceof StringReference s) {
            return "\"" + escape(s.value()) + "\"";
        } else if (depth > 4) {
            return "…";
        } else if (o instanceof ArrayReference array) {
            int size = array.length();
            return items(size == 0 ? List.of() : array.getValues(0, Math.min(size, ITEMS)), size, "[", "]", depth);
        } else if (isNode(o)) {
            return depth == 0 || shape(o).kind != Kind.LIST ? "(" + valueOf(o) + ")" : chain(o);
        }
        return object(o, depth);
    }

    private String object(ObjectReference o, int depth) {
        Row row = row(o);
        if (row != null) {
            boolean set = family(o).endsWith("Set12");
            return items(row.values, row.size, set ? "{" : "[", set ? "}" : "]", depth);
        }
        switch (family(o)) {
            case "java.lang.Integer", "java.lang.Long", "java.lang.Double", "java.lang.Float", "java.lang.Short",
                 "java.lang.Byte", "java.lang.Character", "java.lang.Boolean" -> {
                return constants.computeIfAbsent(o.uniqueID(), id -> show(get(o, "value"), depth));
            }
            case "java.lang.Enum" -> {
                return get(o, "name") instanceof StringReference s ? s.value() : "?";
            }
            case "java.lang.AbstractStringBuilder" -> {
                return "\"" + escape(builder(o)) + "\"";
            }
            case "java.util.ImmutableCollections$SetN" -> {
                return pairs(get(o, "elements"), 1, depth);
            }
            case "java.util.ImmutableCollections$MapN" -> {
                return pairs(get(o, "table"), 2, depth);
            }
            case "java.util.ImmutableCollections$Map1" -> {
                return "{" + entry(get(o, "k0"), depth) + "=" + entry(get(o, "v0"), depth) + "}";
            }
            case "java.util.HashSet" -> {
                return get(o, "map") instanceof ObjectReference map ? map(map, depth, false) : "{}";
            }
            case "java.util.TreeSet" -> {
                return get(o, "m") instanceof ObjectReference map && isMap(map) ? map(map, depth, false) : "{…}";
            }
            case "java.util.HashMap", "java.util.LinkedHashMap", "java.util.TreeMap" -> {
                return map(o, depth, true);
            }
            default -> {
                String type = o.referenceType().name();
                if (type.contains("$$Lambda")) {
                    return "λ";
                }
                Value key = get(o, "key"), value = get(o, "value");
                if (type.startsWith("java.") && type.matches(".*(Entry|Node)$")) {
                    return show(key, depth + 1) + "=" + show(value, depth + 1);
                }
                String name = type.substring(type.lastIndexOf('.') + 1).replaceFirst("^.*\\$(?=\\D)", "");
                if (type.matches("(java|javax|jdk|sun)\\..*") || depth > 1) {
                    return name;
                }
                StringJoiner parts = new StringJoiner(", ", name + "{", "}");
                for (Field field : o.referenceType().allFields()) {
                    if (!field.isStatic() && !field.isSynthetic()) {
                        parts.add(field.name() + "=" + show(read(o, field), depth + 2));
                    }
                }
                return parts.toString();
            }
        }
    }

    /** The first values of something with an order, and how many it has in all. */
    private record Row(List<Value> values, int size) { }

    /** Any kind of list, stack, queue or deque; null if it's something else. */
    private Row row(ObjectReference o) {
        return switch (family(o)) {
            case "java.util.ArrayList" -> slice(get(o, "elementData"), 0, number(o, "size"));
            case "java.util.Vector" -> slice(get(o, "elementData"), 0, number(o, "elementCount"));
            case "java.util.PriorityQueue" -> slice(get(o, "queue"), 0, number(o, "size"));
            case "java.util.Arrays$ArrayList" -> slice(get(o, "a"), 0, Integer.MAX_VALUE);
            case "java.util.ImmutableCollections$ListN" -> slice(get(o, "elements"), 0, Integer.MAX_VALUE);
            case "java.util.ArrayList$SubList" -> slice(get(o, "root") instanceof ObjectReference whole
                    ? get(whole, "elementData") : null, number(o, "offset"), number(o, "size"));
            case "java.util.ImmutableCollections$List12", "java.util.ImmutableCollections$Set12" -> {
                List<Value> values = new ArrayList<>(List.of(get(o, "e0")));
                if (get(o, "e1") instanceof ObjectReference second
                        && !second.referenceType().name().equals("java.lang.Object")) { // means "no second one"
                    values.add(second);
                }
                yield new Row(values, values.size());
            }
            case "java.util.ArrayDeque" -> {
                if (!(get(o, "elements") instanceof ArrayReference ring)) {
                    yield new Row(List.of(), 0);
                }
                int head = number(o, "head"), size = Math.floorMod(number(o, "tail") - head, ring.length());
                int before = Math.min(size, ring.length() - head); // the rest is at the start of the array
                List<Value> values = new ArrayList<>(slice(ring, head, before).values);
                values.addAll(slice(ring, 0, Math.min(size - before, ITEMS - values.size())).values);
                yield new Row(values, size);
            }
            case "java.util.LinkedList" -> {
                List<Value> values = new ArrayList<>();
                for (Value n = get(o, "first"); n instanceof ObjectReference node && values.size() < ITEMS; n = get(node, "next")) {
                    values.add(get(node, "item"));
                }
                yield new Row(values, number(o, "size"));
            }
            default -> null;
        };
    }

    private static Row slice(Value array, int from, int size) {
        if (!(array instanceof ArrayReference a)) {
            return new Row(List.of(), 0);
        }
        int all = Math.min(size, a.length() - from), some = Math.min(all, ITEMS);
        return new Row(some <= 0 ? List.of() : a.getValues(from, some), all);
    }

    private String items(List<Value> values, int size, String open, String close, int depth) {
        StringJoiner joiner = new StringJoiner(", ", open, close);
        values.forEach(value -> joiner.add(show(value, depth + 1)));
        if (size > values.size()) {
            joiner.add("… +" + (size - values.size()));
        }
        return joiner.toString();
    }

    private boolean isMap(ObjectReference o) {
        return family(o).matches("java\\.util\\.(Linked)?HashMap|java\\.util\\.TreeMap");
    }

    /** Entries in the order a for loop over the map would give them. */
    private String map(ObjectReference map, int depth, boolean values) {
        List<ObjectReference> entries = new ArrayList<>();
        switch (family(map)) {
            case "java.util.LinkedHashMap" -> {
                for (Value e = get(map, "head"); e instanceof ObjectReference entry && entries.size() < ITEMS; e = get(entry, "after")) {
                    entries.add(entry);
                }
            }
            case "java.util.TreeMap" -> {
                Deque<ObjectReference> path = new ArrayDeque<>();
                Value at = get(map, "root");
                while ((at != null || !path.isEmpty()) && entries.size() < ITEMS) {
                    for (; at instanceof ObjectReference node; at = get(node, "left")) {
                        path.push(node);
                    }
                    entries.add(path.peek());
                    at = get(path.pop(), "right");
                }
            }
            default -> {
                if (get(map, "table") instanceof ArrayReference table) {
                    for (Value bucket : table.getValues()) {
                        for (Value e = bucket; e instanceof ObjectReference entry && entries.size() < ITEMS; e = get(entry, "next")) {
                            entries.add(entry);
                        }
                    }
                }
            }
        }
        StringJoiner joiner = new StringJoiner(", ", "{", "}");
        for (ObjectReference entry : entries) {
            joiner.add(entry(get(entry, "key"), depth) + (values ? "=" + entry(get(entry, "value"), depth) : ""));
        }
        int size = number(map, "size");
        if (size > entries.size()) {
            joiner.add("… +" + (size - entries.size()));
        }
        return joiner.toString();
    }

    /** Set.of and Map.of: a table with gaps, holding values or key, value, key, value. */
    private String pairs(Value table, int step, int depth) {
        StringJoiner joiner = new StringJoiner(", ", "{", "}");
        if (table instanceof ArrayReference array && array.length() > 0) {
            List<Value> cells = array.getValues(0, Math.min(array.length(), ITEMS * 4));
            for (int i = 0; i + step <= cells.size(); i += step) {
                if (cells.get(i) != null) {
                    joiner.add(entry(cells.get(i), depth) + (step == 2 ? "=" + entry(cells.get(i + 1), depth) : ""));
                }
            }
        }
        return joiner.toString();
    }

    /** Like show, but a node is only itself here, not the whole list behind it. */
    private String entry(Value value, int depth) {
        return value instanceof ObjectReference o && isNode(o) ? "(" + valueOf(o) + ")" : show(value, depth + 1);
    }

    /** StringBuilder keeps Latin-1 or UTF-16 bytes, depending on its content. */
    private String builder(ObjectReference o) {
        int count = Math.min(number(o, "count"), 2_000);
        if (count == 0 || !(get(o, "value") instanceof ArrayReference bytes)) {
            return "";
        }
        boolean wide = get(o, "coder") instanceof ByteValue coder && coder.value() == 1;
        List<Value> raw = bytes.getValues(0, wide ? count * 2 : count);
        StringBuilder text = new StringBuilder();
        for (int i = 0; i < count; i++) {
            if (!wide) {
                text.append((char) (((ByteValue) raw.get(i)).value() & 0xff));
            } else {
                int a = ((ByteValue) raw.get(2 * i)).value() & 0xff, b = ((ByteValue) raw.get(2 * i + 1)).value() & 0xff;
                boolean little = java.nio.ByteOrder.nativeOrder() == java.nio.ByteOrder.LITTLE_ENDIAN;
                text.append((char) (little ? b << 8 | a : a << 8 | b));
            }
        }
        return text.toString();
    }

    private static String escape(String text) {
        StringBuilder escaped = new StringBuilder();
        for (char c : text.toCharArray()) {
            switch (c) {
                case '\\' -> escaped.append("\\\\");
                case '\n' -> escaped.append("\\n");
                case '\t' -> escaped.append("\\t");
                case '\r' -> escaped.append("\\r");
                default -> escaped.append(c < ' ' || c == 0x7f ? String.format("\\u%04x", (int) c) : String.valueOf(c));
            }
        }
        return escaped.toString();
    }

    String fit(String text) {
        return text.length() <= width ? text : text.substring(0, width - 1) + "…";
    }

    // --- what is a node ----------------------------------------------------------

    private enum Kind { LIST, TREE, MANY, GRAPH }

    /** The fields of a class that refers to its own type. */
    private static final class Shape {
        Kind kind;
        Field next, previous, left, right, many;
        final List<Field> links = new ArrayList<>(), data = new ArrayList<>();
    }

    boolean isNode(ObjectReference o) {
        return shape(o) != null;
    }

    private Shape shape(ObjectReference o) {
        return shapes.computeIfAbsent(o.referenceType(), type -> Optional.ofNullable(shapeOf(type))).orElse(null);
    }

    private static Shape shapeOf(ReferenceType type) {
        if (!(type instanceof ClassType) || type.name().matches("(java|javax|jdk|sun)\\..*")) {
            return null;
        }
        Shape shape = new Shape();
        String signature = type.signature().substring(0, type.signature().length() - 1); // without the ;
        for (Field field : type.allFields()) {
            String name = field.name().toLowerCase();
            if (field.isStatic() || field.isSynthetic()) {
                continue;
            }
            String generic = field.genericSignature() == null ? field.signature() : field.genericSignature();
            if (field.typeName().equals(type.name())) {
                if (name.startsWith("next")) {
                    shape.next = field;
                } else if (name.startsWith("prev")) {
                    shape.previous = field;
                } else if (name.startsWith("left")) {
                    shape.left = field;
                } else if (name.startsWith("right")) {
                    shape.right = field;
                } else {
                    shape.links.add(field);
                }
            } else if (generic.contains(signature + ";") || generic.contains(signature + "<")) {
                shape.many = field; // children, neighbors
            } else {
                shape.data.add(field);
            }
        }
        if (shape.next != null) {
            shape.kind = Kind.LIST;
        } else if (shape.left != null && shape.right != null) {
            shape.kind = Kind.TREE;
        } else if (shape.many != null) {
            shape.kind = shape.many.name().toLowerCase().matches("(neighbou?r|adj|edge).*") ? Kind.GRAPH : Kind.MANY;
        } else if (!shape.links.isEmpty()) {
            shape.kind = Kind.MANY;
        } else {
            return null;
        }
        return shape;
    }

    /** What is stored in a node: its value, or key=value. */
    private String valueOf(ObjectReference node) {
        List<Field> data = shape(node).data;
        Field key = null, value = null;
        for (Field field : data) {
            switch (field.name().toLowerCase()) {
                case "key" -> key = field;
                case "val", "value", "data" -> value = field;
                default -> { }
            }
        }
        if (key != null && value != null) {
            return show(read(node, key), 3) + "=" + show(read(node, value), 3);
        }
        Field field = value != null ? value : key != null ? key : data.isEmpty() ? null : data.get(0);
        if (field == null) {
            return "•";
        }
        Value held = read(node, field);
        return held instanceof BooleanValue flag && value == null ? (flag.value() ? "✓" : "•") : show(held, 3);
    }

    private String chain(ObjectReference node) {
        StringJoiner joiner = new StringJoiner("→");
        Set<Long> seen = new HashSet<>();
        for (Value at = node; at instanceof ObjectReference o; at = read(o, shape(o).next)) {
            if (!seen.add(o.uniqueID()) || seen.size() > 8) {
                return joiner.add("…").toString();
            }
            joiner.add(valueOf(o));
        }
        return joiner.toString();
    }

    // --- linked lists ------------------------------------------------------------

    private void lists(List<ObjectReference> starts, Map<Long, List<String>> labels, List<Line> lines) {
        Map<Long, ObjectReference> all = new LinkedHashMap<>();
        Set<Long> pointedAt = new HashSet<>();
        for (ObjectReference start : starts) {
            for (ObjectReference at = start; at != null && all.size() < NODES && !all.containsKey(at.uniqueID()); ) {
                all.put(at.uniqueID(), at);
                at = (ObjectReference) read(at, shape(at).next);
                if (at != null) {
                    pointedAt.add(at.uniqueID());
                }
            }
        }
        Set<Long> drawn = new HashSet<>();
        for (ObjectReference node : all.values()) {
            if (!pointedAt.contains(node.uniqueID())) {
                list(node, labels, drawn, lines);
            }
        }
        for (ObjectReference node : all.values()) { // what's left are closed circles
            if (!drawn.contains(node.uniqueID())) {
                list(node, labels, drawn, lines);
            }
        }
    }

    private void list(ObjectReference head, Map<Long, List<String>> labels, Set<Long> drawn, List<Line> lines) {
        List<ObjectReference> nodes = new ArrayList<>();
        Set<Long> here = new HashSet<>();
        ObjectReference at = head;
        while (at != null && !drawn.contains(at.uniqueID()) && nodes.size() < NODES) {
            drawn.add(at.uniqueID());
            here.add(at.uniqueID());
            nodes.add(at);
            at = (ObjectReference) read(at, shape(at).next);
        }

        StringBuilder text = new StringBuilder();
        Labels row = new Labels();
        int hidden = 0;
        for (int i = 0; i <= nodes.size(); i++) {
            String piece, label = null;
            if (i == nodes.size()) {
                piece = at == null ? "null" : nodes.size() >= NODES ? "…"
                        : here.contains(at.uniqueID()) ? "↺ back to (" + valueOf(at) + ")"
                        : "(" + valueOf(at) + ") above";
            } else {
                ObjectReference node = nodes.get(i);
                List<String> names = labels.get(node.uniqueID());
                if (names == null && i >= 12 && i < nodes.size() - 2) {
                    hidden++;
                    continue;
                }
                label = names == null ? null : String.join(",", names);
                piece = valueOf(node);
            }
            if (hidden > 0) {
                piece = "…" + hidden + " more… → " + piece;
            }
            String arrow = i == 0 ? "" : i < nodes.size() && hidden == 0 && isMutual(nodes.get(i - 1), nodes.get(i)) ? " ⇄ " : " → ";
            if (text.length() + arrow.length() + piece.length() > width && !text.isEmpty()) {
                lines.add(new Line(text.toString(), text.toString()));
                row.write(lines);
                text = new StringBuilder(" ");
                row = new Labels();
            }
            text.append(arrow);
            if (label != null) {
                int skip = hidden > 0 ? piece.lastIndexOf("→ ") + 2 : 0;
                row.mark(text.length() + skip, label);
            }
            hidden = 0;
            text.append(piece);
        }
        lines.add(new Line(fit(text.toString()), text.toString()));
        row.write(lines);

        for (Field link : shape(head).links) { // e.g. random
            StringJoiner joiner = new StringJoiner(", ", "  " + link.name() + ": ", "");
            for (ObjectReference node : nodes.subList(0, Math.min(nodes.size(), 12))) {
                Value target = read(node, link);
                joiner.add(valueOf(node) + "→" + (target == null ? "null" : valueOf((ObjectReference) target)));
            }
            lines.add(new Line(fit(joiner.toString()), joiner.toString()));
        }
    }

    private boolean isMutual(ObjectReference node, ObjectReference next) {
        Field previous = shape(next).previous;
        return previous != null && node.equals(read(next, previous));
    }

    // --- trees -------------------------------------------------------------------

    private record Child(String name, ObjectReference node) { }

    private List<Child> children(ObjectReference node) {
        Shape shape = shape(node);
        List<Child> children = new ArrayList<>();
        if (shape.left != null) {
            add(children, "L ", read(node, shape.left));
        }
        if (shape.right != null) {
            add(children, "R ", read(node, shape.right));
        }
        for (Field link : shape.links) {
            if (!link.name().toLowerCase().startsWith("parent")) {
                add(children, link.name() + " ", read(node, link));
            }
        }
        if (shape.many != null && read(node, shape.many) instanceof ObjectReference many) {
            if (many instanceof ArrayReference array) {
                for (int i = 0; i < array.length(); i++) {
                    add(children, array.length() == 26 ? (char) ('a' + i) + " " : i + " ", array.getValue(i));
                }
            } else if (row(many) != null) {
                row(many).values.forEach(value -> add(children, "", value));
            } else if (family(many).endsWith("HashMap") && get(many, "table") instanceof ArrayReference table) {
                for (Value bucket : table.getValues()) {
                    for (Value e = bucket; e instanceof ObjectReference entry; e = get(entry, "next")) {
                        add(children, show(get(entry, "key"), 3) + " ", get(entry, "value"));
                    }
                }
            }
        }
        return children;
    }

    private void add(List<Child> children, String name, Value value) {
        if (value instanceof ObjectReference node && isNode(node)) {
            children.add(new Child(name, node));
        }
    }

    /** Every node reachable from the variables, and the ones nothing points at. */
    private List<ObjectReference> roots(List<ObjectReference> starts, Map<Long, ObjectReference> all) {
        Set<Long> pointedAt = new HashSet<>();
        Deque<ObjectReference> queue = new ArrayDeque<>(starts);
        while (!queue.isEmpty() && all.size() < NODES) {
            ObjectReference node = queue.poll();
            if (all.putIfAbsent(node.uniqueID(), node) == null) {
                for (Child child : children(node)) {
                    pointedAt.add(child.node.uniqueID());
                    queue.add(child.node);
                }
            }
        }
        List<ObjectReference> roots = new ArrayList<>(
                all.values().stream().filter(n -> !pointedAt.contains(n.uniqueID())).toList());
        return roots.isEmpty() ? List.of(starts.get(0)) : roots; // all in a circle
    }

    private void trees(List<ObjectReference> starts, Map<Long, List<String>> labels, List<Line> lines) {
        Set<Long> visible = new HashSet<>();
        Map<Long, ObjectReference> all = new LinkedHashMap<>();
        List<ObjectReference> tops = new ArrayList<>(roots(starts, all));
        // When a tree is too big to draw completely, still show where the variables are.
        starts.stream().filter(n -> labels.containsKey(n.uniqueID())).forEach(tops::add);
        for (ObjectReference top : tops) {
            if (visible.contains(top.uniqueID()) || lines.size() > ROWS) {
                continue;
            }
            if (!lines.isEmpty()) {
                lines.add(new Line("", null));
            }
            Box box = null;
            for (int levels : all.size() < 64 ? new int[] {12, 6, 5, 4, 3} : new int[] {6, 5, 4, 3}) {
                Set<Long> drawn = new HashSet<>();
                box = shape(top).kind == Kind.TREE ? box(top, labels, new HashSet<>(), drawn, levels) : null;
                if (box != null && box.width() <= width) {
                    visible.addAll(drawn);
                    break;
                }
                box = null;
            }
            if (box != null) {
                box.rows.forEach(row -> lines.add(new Line(row.stripTrailing(), row.replaceAll("‹.*?›|\\s", ""))));
            } else {
                outline(top, "", "", labels, visible, lines);
            }
        }
    }

    private String labelled(ObjectReference node, Map<Long, List<String>> labels) {
        List<String> names = labels.get(node.uniqueID());
        return valueOf(node) + (names == null ? "" : "‹" + String.join(",", names) + "›");
    }

    /** A drawn subtree. middle is the column where its root is attached. */
    private record Box(List<String> rows, int middle) {
        int width() {
            return rows.stream().mapToInt(String::length).max().orElse(0);
        }
    }

    /** Top-down drawing of so many levels, or null if there's a circle in it. */
    private Box box(ObjectReference node, Map<Long, List<String>> labels, Set<Long> path, Set<Long> drawn, int levels) {
        if (!path.add(node.uniqueID())) {
            return null;
        }
        drawn.add(node.uniqueID());
        String text = labelled(node, labels);
        Value left = read(node, shape(node).left), right = read(node, shape(node).right);
        if (levels == 1 && (left != null || right != null)) {
            path.remove(node.uniqueID());
            return new Box(List.of(text + "…"), valueOf(node).length() / 2);
        }
        Box l = left == null ? null : box((ObjectReference) left, labels, path, drawn, levels - 1);
        Box r = right == null ? null : box((ObjectReference) right, labels, path, drawn, levels - 1);
        path.remove(node.uniqueID());
        if (left != null && l == null || right != null && r == null) {
            return null;
        }
        int centre = valueOf(node).length() / 2;
        if (l == null && r == null) {
            return new Box(List.of(text), centre);
        }

        int offset = l == null ? 0 : l.width() + 2; // where the right subtree starts
        int from = l == null ? -1 : l.middle, to = r == null ? -1 : offset + r.middle;
        int middle = l == null ? to - 2 : r == null ? from + 2 : (from + to) / 2;
        int shift = Math.max(0, centre - middle); // the label may stick out on the left
        middle += shift;

        StringBuilder link = new StringBuilder(" ".repeat(Math.max(0, (l == null ? middle : from + shift))));
        for (int c = link.length(); c <= (r == null ? middle : to + shift); c++) {
            link.append(c == middle ? (l == null ? '└' : r == null ? '┘' : '┴')
                    : l != null && c == from + shift ? '┌' : r != null && c == to + shift ? '┐' : '─');
        }
        List<String> rows = new ArrayList<>();
        rows.add(" ".repeat(middle - centre) + text);
        rows.add(link.toString());
        for (int i = 0; i < Math.max(l == null ? 0 : l.rows.size(), r == null ? 0 : r.rows.size()); i++) {
            StringBuilder row = new StringBuilder(" ".repeat(shift));
            if (l != null && i < l.rows.size()) {
                row.append(l.rows.get(i));
            }
            if (r != null && i < r.rows.size()) {
                row.append(" ".repeat(Math.max(0, shift + offset - row.length()))).append(r.rows.get(i));
            }
            rows.add(row.toString());
        }
        return new Box(rows, middle);
    }

    /** For wide trees, tries, and nodes with many children. */
    private void outline(ObjectReference node, String first, String rest, Map<Long, List<String>> labels,
                         Set<Long> seen, List<Line> lines) {
        if (lines.size() > ROWS) {
            return;
        }
        if (!seen.add(node.uniqueID())) {
            lines.add(new Line(fit(first + "↺ (" + valueOf(node) + ")"), first + "↺"));
            return;
        }
        lines.add(new Line(fit(first + labelled(node, labels)), first + valueOf(node)));
        List<Child> children = children(node);
        for (int i = 0; i < children.size(); i++) {
            boolean last = i == children.size() - 1;
            outline(children.get(i).node, rest + (last ? "└─ " : "├─ ") + children.get(i).name,
                    rest + (last ? "   " : "│  "), labels, seen, lines);
        }
    }

    // --- graphs --------------------------------------------------------------------

    /** Each node with its neighbours: 1: 2, 4 */
    private void graph(List<ObjectReference> starts, Map<Long, List<String>> labels, List<Line> lines) {
        Map<Long, ObjectReference> all = new LinkedHashMap<>();
        roots(starts, all);
        for (ObjectReference node : all.values()) {
            StringJoiner joiner = new StringJoiner(", ");
            children(node).forEach(child -> joiner.add(valueOf(child.node)));
            lines.add(new Line(fit(labelled(node, labels) + ": " + joiner), node.uniqueID() + ": " + joiner));
        }
    }

    // --- reading fields --------------------------------------------------------------

    private Value get(ObjectReference o, String name) {
        Field field = fields.computeIfAbsent(o.referenceType(), type -> {
            Map<String, Field> byName = new HashMap<>();
            type.allFields().forEach(f -> byName.putIfAbsent(f.name(), f));
            return byName;
        }).get(name);
        return field == null || field.isStatic() ? null : read(o, field);
    }

    Value read(ObjectReference o, Field field) {
        used.put(o.uniqueID(), o);
        return memory.computeIfAbsent(o.uniqueID(), id -> fieldsOf(o)).get(field);
    }

    /** All fields of an object, in one round trip. */
    private static Map<Field, Value> fieldsOf(ObjectReference o) {
        return o.getValues(o.referenceType().allFields().stream().filter(f -> !f.isStatic()).toList());
    }

    private int number(ObjectReference o, String name) {
        return get(o, name) instanceof IntegerValue i ? i.value() : 0;
    }

    private static final Set<String> KNOWN = Set.of(
            "java.lang.Integer", "java.lang.Long", "java.lang.Double", "java.lang.Float", "java.lang.Short",
            "java.lang.Byte", "java.lang.Character", "java.lang.Boolean", "java.lang.Enum",
            "java.lang.AbstractStringBuilder", "java.util.ArrayList", "java.util.Vector", "java.util.PriorityQueue",
            "java.util.Arrays$ArrayList", "java.util.ImmutableCollections$ListN",
            "java.util.ImmutableCollections$List12", "java.util.ImmutableCollections$SetN",
            "java.util.ImmutableCollections$Set12", "java.util.ImmutableCollections$MapN",
            "java.util.ImmutableCollections$Map1", "java.util.ArrayList$SubList", "java.util.ArrayDeque", "java.util.LinkedList",
            "java.util.HashSet", "java.util.TreeSet", "java.util.HashMap", "java.util.LinkedHashMap",
            "java.util.TreeMap");

    /** The JDK class this object is, or extends, if it's one we can read. */
    private String family(ObjectReference o) {
        return families.computeIfAbsent(o.referenceType(), type -> {
            ReferenceType at = type;
            while (at instanceof ClassType c) {
                if (KNOWN.contains(at.name())) {
                    return at.name();
                }
                at = c.superclass();
            }
            return "";
        });
    }
}
