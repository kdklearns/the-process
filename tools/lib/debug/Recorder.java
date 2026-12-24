import com.sun.jdi.*;
import com.sun.jdi.connect.Connector;
import com.sun.jdi.connect.LaunchingConnector;
import com.sun.jdi.event.*;
import com.sun.jdi.request.*;

import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/**
 * Runs a Test class and records every line its solution executes.
 *
 * Uses the Java Debug Interface, the same one jdb and IntelliJ are built on.
 * Prints one JSON object per step, then one with the ending. view.lua
 * reads them.
 *
 * Arguments: classpath, test class, panel width, maximum number of steps, and
 * the revision that stands in for the solution, or ""
 */
public final class Recorder {
    /** Give up when this long passes without a new line of the solution. */
    private static final long QUIET_NANOS = 10_000_000_000L;
    private static final int FRAMES = 8;

    private final String classpath, test, home, revision;
    private final int width, limit;
    private final PrintStream json =
            new PrintStream(new FileOutputStream(FileDescriptor.out), false, StandardCharsets.UTF_8);
    private final StringBuffer output = new StringBuffer(), errors = new StringBuffer();

    /** What the panel showed at the previous step of each call, to find changes. */
    private final Map<Integer, Set<String>> shown = new HashMap<>();
    private final Map<String, String> sources = new HashMap<>();
    private final Map<Method, Boolean> skipped = new HashMap<>();
    /** Where each call was last, to tell a new line from more of the same one. */
    private final Map<Integer, Place> places = new HashMap<>();
    private Painter painter;
    private int steps, base, deepest, returnedTo;
    private String returned = "", crash = "";

    private Recorder(String[] args) {
        classpath = args[0];
        test = args[1];
        home = test.substring(0, test.lastIndexOf('.') + 1); // the problem's package
        width = Integer.parseInt(args[2]);
        limit = Integer.parseInt(args[3]);
        revision = args[4];
    }

    public static void main(String[] args) throws Exception {
        new Recorder(args).run();
        System.exit(0); // don't wait for reader threads
    }

    private void run() throws Exception {
        VirtualMachine vm = launch();
        Process program = vm.process();
        Runtime.getRuntime().addShutdownHook(new Thread(program::destroyForcibly));
        program.getOutputStream().close();
        Thread out = collect(program.getInputStream(), output);
        Thread err = collect(program.getErrorStream(), errors);
        painter = new Painter(width);

        String ending;
        try {
            ending = follow(vm);
        } catch (VMDisconnectedException e) {
            ending = "finished";
        }
        if (!ending.equals("finished")) {
            program.destroyForcibly();
        }
        out.join(2_000);
        err.join(2_000);
        if (!crash.isEmpty()) {
            ending = "crashed";
        } else if (ending.equals("finished") && errors.indexOf("Exception in thread") >= 0) {
            ending = "crashed"; // in the test itself, outside the solution
        }
        emit("{\"end\":" + quote(ending) + ",\"note\":" + quote(returned)
                + ",\"output\":" + array(lines(output, 200)) + ",\"errors\":" + array(lines(errors, 30)) + "}");
    }

    private VirtualMachine launch() throws Exception {
        LaunchingConnector connector = Bootstrap.virtualMachineManager().defaultConnector();
        Map<String, Connector.Argument> arguments = connector.defaultArguments();
        arguments.get("main").setValue(test);
        arguments.get("options").setValue("-cp " + classpath
                + " -Xmx512m -XX:-UsePerfData -XX:+UseSerialGC -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8");
        return connector.launch(arguments);
    }

    // --- following the program -------------------------------------------------

    /**
     * Puts a breakpoint on every line of the solution. Single-stepping would be
     * the obvious way, but it slows the JDK's own code down so much that sorting
     * a big array looks like an endless loop.
     */
    private String follow(VirtualMachine vm) throws Exception {
        EventRequestManager requests = vm.eventRequestManager();
        ClassPrepareRequest loaded = requests.createClassPrepareRequest();
        loaded.addClassFilter(home + "*");
        loaded.enable();
        ExceptionRequest exception = requests.createExceptionRequest(null, false, true);
        exception.enable();
        MethodExitRequest exit = null;
        ThreadReference thread = null; // the first one to reach the solution
        int elsewhere = 0;

        long progress = System.nanoTime();
        while (true) {
            EventSet events = vm.eventQueue().remove(1_000);
            if (System.nanoTime() - progress > QUIET_NANOS) {
                return "stuck";
            }
            if (events == null) {
                continue;
            }
            for (Event event : events) {
                switch (event) {
                    case VMDeathEvent e -> { return "finished"; }
                    case VMDisconnectEvent e -> { return "finished"; }
                    case ClassPrepareEvent e -> watch(e.referenceType(), requests);
                    case BreakpointEvent e -> {
                        if (thread == null) {
                            thread = e.thread();
                            exit = requests.createMethodExitRequest();
                            exit.addThreadFilter(thread);
                            exit.addClassFilter(home + "*");
                        }
                        if (!e.thread().equals(thread)) {
                            if (++elsewhere > limit) {
                                return "limit";
                            }
                            break;
                        }
                        progress = System.nanoTime();
                        if (e.request().getProperty("line") != null) {
                            line(thread, e.location());
                        }
                        if (e.request().getProperty("return") != null) {
                            exit.enable(); // the very next thing to happen, and it knows the value
                        }
                    }
                    case MethodExitEvent e -> {
                        exit.disable();
                        returned(thread, e);
                    }
                    case ExceptionEvent e -> {
                        requests.breakpointRequests().forEach(EventRequest::disable);
                        loaded.disable();
                        exception.disable();
                        crashed(e);
                    }
                    default -> { }
                }
                if (steps >= limit) {
                    return "limit";
                }
                if (deepest > limit / 5) {
                    return "deep"; // almost certainly recursion that never ends
                }
            }
            events.resume();
        }
    }

    private void watch(ReferenceType type, EventRequestManager requests) {
        if (!isSolution(type.name())) {
            return;
        }
        for (Method method : type.methods()) {
            if (method.isAbstract() || method.isNative() || isSkipped(method)) {
                continue;
            }
            Map<Long, BreakpointRequest> made = new HashMap<>();
            try {
                for (Location location : method.allLineLocations()) {
                    made.computeIfAbsent(location.codeIndex(), i -> requests.createBreakpointRequest(location))
                            .putProperty("line", true);
                }
            } catch (AbsentInformationException e) {
                continue;
            }
            if (!method.returnTypeName().equals("void")) {
                for (int index : returns(method.bytecodes())) {
                    made.computeIfAbsent((long) index,
                            i -> requests.createBreakpointRequest(method.locationOfCodeIndex(i))).putProperty("return", true);
                }
            }
            made.values().forEach(EventRequest::enable);
        }
    }

    /** Where the return instructions are. All others are only skipped, by their length. */
    static List<Integer> returns(byte[] code) {
        List<Integer> found = new ArrayList<>();
        for (int i = 0; i < code.length; ) {
            int op = code[i] & 0xff;
            if (op >= 0xac && op <= 0xb0) { // ireturn, lreturn, freturn, dreturn, areturn
                found.add(i);
            }
            int aligned = (i & ~3) + 4;
            i += switch (op) {
                case 0x10, 0x12, 0x15, 0x16, 0x17, 0x18, 0x19, 0x36, 0x37, 0x38, 0x39, 0x3a, 0xa9, 0xbc -> 2;
                case 0x11, 0x13, 0x14, 0x84, 0xbb, 0xbd, 0xc0, 0xc1, 0xc6, 0xc7 -> 3;
                case 0xc5 -> 4;                                          // multianewarray
                case 0xb9, 0xba, 0xc8, 0xc9 -> 5;                        // invokeinterface, invokedynamic, goto_w
                case 0xc4 -> (code[i + 1] & 0xff) == 0x84 ? 6 : 4;       // wide
                case 0xaa -> aligned - i + 12 + 4 * (int4(code, aligned + 8) - int4(code, aligned + 4) + 1);
                case 0xab -> aligned - i + 8 + 8 * int4(code, aligned + 4);
                default -> op >= 0x99 && op <= 0xa8 || op >= 0xb2 && op <= 0xb8 ? 3 : 1; // jumps, fields, calls
            };
        }
        return found;
    }

    private static int int4(byte[] code, int at) {
        return java.nio.ByteBuffer.wrap(code, at, 4).getInt();
    }

    /** Not worth walking through: the test itself, and node classes. */
    private boolean isSolution(Location location) {
        return isSolution(location.declaringType().name());
    }

    private boolean isSolution(String type) {
        return type.startsWith(home) && !type.equals(test) && !type.startsWith(test + "$")
                && !type.endsWith("Node") && !type.contains("$$Lambda");
    }

    /** Code nobody wrote: bridges, and constructors that only exist implicitly. */
    private boolean isSkipped(Method method) {
        return skipped.computeIfAbsent(method, m -> {
            if (m.isBridge() || m.isStaticInitializer()) {
                return true;
            }
            try {
                return m.isConstructor()
                        && m.allLineLocations().stream().map(Location::lineNumber).distinct().count() <= 1;
            } catch (AbsentInformationException e) {
                return true;
            }
        });
    }

    /** Back in the caller, in the middle of its line. */
    private void returned(ThreadReference thread, MethodExitEvent event) throws Exception {
        returned = name(event.method()) + " returned " + painter.result(event.returnValue());
        returnedTo = thread.frameCount() - 1;
        Location caller = thread.frame(1).location();
        if (isSolution(caller) && !isSkipped(caller.method())) {
            String note = returned;
            send(caller, describe(thread, caller, 1), "", true);
            returned = note; // the caller's next line shows it too
        }
    }

    private void crashed(ExceptionEvent event) throws Exception {
        String type = event.exception().referenceType().name();
        crash = type.substring(type.lastIndexOf('.') + 1);
        ThreadReference thread = event.thread();
        List<StackFrame> frames = thread.frames(0, Math.min(thread.frameCount(), 200));
        int top = 0; // the JDK may have thrown it, several calls further in
        while (top < frames.size() && !isSolution(frames.get(top).location())) {
            top++;
        }
        if (top == frames.size()) {
            return; // the test's own fault, its stack trace says enough
        }
        Location location = frames.get(top).location();
        List<String> json = describe(thread, location, top); // before getMessage: that call invalidates frames
        String message = "";
        try {
            Method getMessage = event.exception().referenceType()
                    .methodsByName("getMessage", "()Ljava/lang/String;").get(0);
            Value value = event.exception().invokeMethod(
                    thread, getMessage, List.of(), ObjectReference.INVOKE_SINGLE_THREADED);
            message = value instanceof StringReference s ? ": " + s.value() : "";
        } catch (Exception e) {
            // the type alone will do
        }
        crash += message;
        send(location, json, crash, false);
    }

    // --- one step --------------------------------------------------------------

    private record Place(Method method, int line, long index) { }

    private void line(ThreadReference thread, Location location) throws Exception {
        int depth = thread.frameCount();
        places.keySet().removeIf(d -> d > depth);
        Place now = new Place(location.method(), location.lineNumber(), location.codeIndex());
        Place before = places.put(depth, now);
        if (before != null && before.method.equals(now.method) && before.line == now.line && before.index < now.index) {
            return; // further along on the same line
        }
        if (!returned.isEmpty() && depth > returnedTo) {
            returned = ""; // already on to the next call
        }
        send(location, describe(thread, location, 0), "", false);
    }

    private void send(Location location, List<String> body, String error, boolean middle) {
        steps++;
        emit("{\"file\":" + quote(source(location)) + ",\"line\":" + location.lineNumber()
                + ",\"method\":" + quote(name(location.method())) + "," + String.join(",", body)
                + ",\"middle\":" + middle + ",\"note\":" + quote(returned) + ",\"error\":" + quote(error) + "}");
        returned = "";
    }

    /** The parts of a step that need the program's memory, as JSON fields. */
    private List<String> describe(ThreadReference thread, Location location, int top) throws Exception {
        int depth = thread.frameCount() - top;
        base = steps == 0 ? depth : Math.min(base, depth);
        deepest = Math.max(deepest, depth - base);
        boolean fresh = location.codeIndex() == 0;
        shown.keySet().removeIf(d -> d > depth || fresh && d == depth);

        List<Painter.Line> lines;
        try {
            lines = paint(thread, depth, top);
        } catch (VMDisconnectedException e) {
            throw e;
        } catch (RuntimeException | AbsentInformationException e) {
            lines = List.of(new Painter.Line("(could not read this step: " + e + ")", null));
        }

        Set<String> before = shown.get(depth), now = new HashSet<>();
        List<String> text = new ArrayList<>(), changed = new ArrayList<>();
        for (Painter.Line line : lines) {
            text.add(line.text());
            if (line.identity() != null) {
                now.add(line.identity());
                if (before != null && !before.contains(line.identity())) {
                    changed.add(String.valueOf(text.size()));
                }
            }
        }
        shown.put(depth, now);
        return List.of("\"depth\":" + depth, "\"text\":" + array(text),
                "\"changed\":[" + String.join(",", changed) + "]",
                "\"output\":" + array(lines(output, 8)));
    }

    private List<Painter.Line> paint(ThreadReference thread, int depth, int top) throws Exception {
        painter.begin();
        List<StackFrame> mine = new ArrayList<>();
        for (StackFrame frame : thread.frames(top, Math.min(depth, FRAMES))) {
            if (isSolution(frame.location())) {
                mine.add(frame);
            }
        }
        if (depth > FRAMES) { // the outermost call usually holds the whole tree
            StackFrame outermost = thread.frame(top + depth - base);
            if (isSolution(outermost.location())) {
                mine.add(outermost);
            }
        }

        List<Painter.Line> lines = new ArrayList<>();
        if (mine.size() > 1) {
            calls(mine, depth, lines);
        }
        List<Value> outer = new ArrayList<>();
        for (StackFrame frame : mine.subList(1, mine.size())) {
            outer.addAll(nodes(frame));
        }
        StackFrame current = mine.get(0);
        painter.paint(variables(current), outer, code(current.location()), lines);
        return lines;
    }

    private void calls(List<StackFrame> mine, int depth, List<Painter.Line> lines) throws Exception {
        lines.add(new Painter.Line("Calls", null));
        int from = Math.min(mine.size(), 6) - 1;
        if (depth - base > from) {
            lines.add(new Painter.Line("  … " + (depth - base - from) + " more", null));
        }
        for (int i = from; i >= 0; i--) {
            StackFrame frame = mine.get(i);
            List<String> arguments = new ArrayList<>();
            try {
                List<LocalVariable> own = frame.visibleVariables().stream().filter(LocalVariable::isArgument).toList();
                Map<LocalVariable, Value> values = own.isEmpty() ? Map.of() : frame.getValues(own);
                own.forEach(variable -> arguments.add(painter.brief(values.get(variable))));
            } catch (AbsentInformationException e) {
                arguments.add("…");
            }
            String call = "  " + name(frame.location().method()) + "(" + String.join(", ", arguments) + ")";
            lines.add(new Painter.Line(painter.fit(call + (i == 0 ? "  ← here" : "")), null));
        }
        lines.add(new Painter.Line("", null));
    }

    /** What an outer call holds of the program's own types. */
    private static Collection<Value> nodes(StackFrame frame) {
        try {
            List<LocalVariable> own = frame.visibleVariables().stream()
                    .filter(v -> v.signature().startsWith("L") && !v.signature().startsWith("Ljava/")).toList();
            return own.isEmpty() ? List.of() : frame.getValues(own).values();
        } catch (AbsentInformationException e) {
            return List.of();
        }
    }

    /** Locals in the order they were declared, then the fields of `this`. */
    private Map<String, Value> variables(StackFrame frame) {
        Map<String, Value> variables = new LinkedHashMap<>();
        try {
            List<LocalVariable> locals = new ArrayList<>(frame.visibleVariables());
            Collections.sort(locals);
            Map<LocalVariable, Value> values = frame.getValues(locals);
            locals.forEach(local -> variables.put(local.name(), values.get(local)));
        } catch (AbsentInformationException e) {
            // compiled without -g: nothing to show
        }
        ObjectReference self = frame.thisObject();
        if (self != null && painter.isNode(self)) {
            variables.put("this", self);
        } else if (self != null) {
            for (Field field : self.referenceType().allFields()) {
                if (!field.isStatic() && !field.isSynthetic()) {
                    String name = field.name();
                    variables.put(variables.containsKey(name) ? "this." + name : name, painter.read(self, field));
                }
            }
        }
        return variables;
    }

    // --- small things ----------------------------------------------------------

    private static String name(Method method) {
        String name = method.name();
        if (name.startsWith("lambda$")) {
            return "lambda in " + name.split("\\$")[1];
        }
        String type = method.declaringType().name();
        return method.isConstructor() ? "new " + type.substring(type.lastIndexOf('.') + 1) : name;
    }

    private String source(Location location) {
        try {
            if (!revision.isEmpty() && revision.endsWith("/" + location.sourceName())) {
                return revision; // compiled as part of another package
            }
            for (String root : List.of("src/main/java/", "src/test/java/")) {
                if (Files.exists(Path.of(root + location.sourcePath()))) {
                    return root + location.sourcePath();
                }
            }
        } catch (AbsentInformationException e) {
            // fall through
        }
        return "";
    }

    private String code(Location location) {
        return sources.computeIfAbsent(source(location), file -> {
            try {
                return file.isEmpty() ? "" : Files.readString(Path.of(file));
            } catch (IOException e) {
                return "";
            }
        });
    }

    private static Thread collect(InputStream stream, StringBuffer into) {
        Thread thread = new Thread(() -> {
            try (var reader = new java.io.InputStreamReader(stream, StandardCharsets.UTF_8)) {
                char[] buffer = new char[4096];
                for (int n; (n = reader.read(buffer)) >= 0; ) {
                    if (into.length() < 200_000) { // an endless loop can print a lot
                        into.append(buffer, 0, n);
                    }
                }
            } catch (IOException e) {
                // the program is gone
            }
        });
        thread.setDaemon(true);
        thread.start();
        return thread;
    }

    /** The last few lines of what was printed. */
    private static List<String> lines(StringBuffer text, int most) {
        List<String> lines = text.toString().stripTrailing().lines().toList();
        return lines.subList(Math.max(0, lines.size() - most), lines.size());
    }

    private void emit(String line) {
        json.println(line);
        json.flush();
        if (json.checkError()) {
            System.exit(1); // nvim is gone, so stop the program too
        }
    }

    private static String array(List<String> strings) {
        StringJoiner joiner = new StringJoiner(",", "[", "]");
        strings.forEach(s -> joiner.add(quote(s)));
        return joiner.toString();
    }

    private static String quote(String text) {
        StringBuilder quoted = new StringBuilder("\"");
        text.codePoints().forEach(c -> {
            if (c == '"' || c == '\\') {
                quoted.append('\\').append((char) c);
            } else if (c < ' ' || c == 0x7f) {
                quoted.append(String.format("\\u%04x", c));
            } else if (c >= 0xd800 && c <= 0xdfff) {
                quoted.append('\ufffd'); // half of a pair, e.g. one char of an emoji
            } else {
                quoted.appendCodePoint(c);
            }
        });
        return quoted.append('"').toString();
    }
}
