package monkey.film;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.NativeImage;
import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintWriter;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import monkey.film.mixin.HudAccessor;
import monkey.film.mixin.MouseAccessor;
import monkey.film.mixin.ScreenAccessor;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;

/**
 * A film camera. direct.py sends it one JSON order a line on port 7777; it answers "ok" once the order has run on the
 * client's own thread. "rec" flies the camera down a path of keys and pipes every frame to ffmpeg, saying "tick N" as
 * each game tick of the take begins so the director can cue the server.
 */
public final class Film implements ClientModInitializer {
    private static final int FPS = 60;
    private static volatile PrintWriter reply;

    private static boolean rolling;
    private static int frame;
    private static int frames;
    private static double[][] path;      // rows of t, x, y, z, yaw, pitch, fov; null is the player's own eyes
    private static double[][] look;      // rows of t, yaw, pitch for the player's head
    private static double[][] mouse;     // rows of t, slot
    private static double msPerFrame;
    private static long due;
    private static Take take;

    @Override
    public void onInitializeClient() {
        Thread listener = new Thread(Film::listen, "film-orders");
        listener.setDaemon(true);
        listener.start();
    }

    private static void listen() {
        try (ServerSocket server = new ServerSocket(7777, 1, InetAddress.getLoopbackAddress())) {
            while (true) {
                try (Socket s = server.accept();
                     BufferedReader in = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8))) {
                    reply = new PrintWriter(s.getOutputStream(), true, StandardCharsets.UTF_8);
                    for (String line; (line = in.readLine()) != null; ) {
                        JsonObject order = JsonParser.parseString(line).getAsJsonObject();
                        Minecraft.getInstance().execute(() -> run(order));
                    }
                }
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
    }

    private static void run(JsonObject o) {
        Minecraft mc = Minecraft.getInstance();
        try {
            String answer = "ok";
            switch (o.get("op").getAsString()) {
                case "state" -> answer = "state " + (mc.player == null ? "none" : "in") + " "
                    + (mc.gui.screen() == null ? "-" : mc.gui.screen().getClass().getSimpleName()) + " "
                    + (mc.player == null ? "" : mc.player.getX() + " " + mc.player.getY() + " " + mc.player.getZ()
                        + " " + mc.player.getHealth() + "/" + mc.player.getMaxHealth())
                    + " sections " + mc.levelRenderer.hasRenderedAllSections();
                case "cmd" -> mc.player.connection.sendCommand(o.get("text").getAsString());
                case "chat" -> mc.player.connection.sendChat(o.get("text").getAsString());
                case "hud" -> ((HudAccessor) mc.gui.hud).film$setHidden(!o.get("on").getAsBoolean());
                case "key" -> key(mc, o.get("name").getAsString()).setDown(o.get("down").getAsBoolean());
                case "grab" -> ((MouseAccessor) mc.mouseHandler).film$setGrabbed(true);
                case "hold" -> mc.player.getInventory().setSelectedSlot(o.get("slot").getAsInt());
                case "look" -> {
                    mc.player.setYRot(o.get("yaw").getAsFloat());
                    mc.player.setXRot(o.get("pitch").getAsFloat());
                }
                case "attack" -> attack(mc, o.get("name").getAsString());
                case "use" -> {
                    mc.gameMode.useItem(mc.player, InteractionHand.MAIN_HAND);
                    mc.player.swing(InteractionHand.MAIN_HAND);
                }
                case "swing" -> mc.player.swing(InteractionHand.MAIN_HAND);
                case "click" -> {
                    AbstractContainerScreen<?> screen = (AbstractContainerScreen<?>) mc.gui.screen();
                    mc.gameMode.handleContainerInput(screen.getMenu().containerId, o.get("slot").getAsInt(),
                        o.has("button") ? o.get("button").getAsInt() : 0, ContainerInput.PICKUP, mc.player);
                }
                case "hover" -> hover(mc, o.get("slot").getAsDouble());
                case "close" -> {
                    if (mc.player != null) mc.player.closeContainer();
                    mc.gui.setScreen(null);
                }
                case "still" -> {
                    File file = new File(o.get("file").getAsString());
                    Screenshot.takeScreenshot(mc.gameRenderer.mainRenderTarget(), image -> {
                        try (image) {
                            image.writeToFile(file);
                        } catch (Exception e) {
                            e.printStackTrace();
                        }
                        reply.println("done");
                    });
                }
                case "view" -> {     // hold the camera somewhere without filming
                    path = keys(o, "path");
                    frame = 0;
                    frames = 1;
                }
                case "rec" -> {
                    path = keys(o, "path");
                    look = keys(o, "look");
                    mouse = keys(o, "mouse");
                    frame = 0;
                    frames = o.get("frames").getAsInt();
                    msPerFrame = o.get("ms").getAsDouble();
                    take = new Take(o.get("file").getAsString(), mc.gameRenderer.mainRenderTarget().width,
                        mc.gameRenderer.mainRenderTarget().height);
                    due = System.nanoTime();
                    rolling = true;
                }
                default -> answer = "what? " + o;
            }
            reply.println(answer);
        } catch (Exception e) {
            e.printStackTrace();
            reply.println("error " + e);
        }
    }

    private static KeyMapping key(Minecraft mc, String name) throws ReflectiveOperationException {
        return (KeyMapping) mc.options.getClass().getField(name).get(mc.options);
    }

    private static void attack(Minecraft mc, String name) {
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e != mc.player && e.getName().getString().equals(name) && e.distanceTo(mc.player) < 6) {
                mc.gameMode.attack(mc.player, e);
                mc.player.swing(InteractionHand.MAIN_HAND);
                return;
            }
        }
        mc.player.swing(InteractionHand.MAIN_HAND);
    }

    private static void hover(Minecraft mc, double slot) {
        if (!(mc.gui.screen() instanceof AbstractContainerScreen<?> screen)) return;
        int low = (int) Math.floor(slot);
        int high = Math.min(low + 1, screen.getMenu().slots.size() - 1);
        Slot a = screen.getMenu().slots.get(low);
        Slot b = screen.getMenu().slots.get(high);
        double part = slot - low;
        double scale = mc.getWindow().getGuiScale();
        double x = ((ScreenAccessor) screen).film$left() + 8 + a.x + (b.x - a.x) * part;
        double y = ((ScreenAccessor) screen).film$top() + 8 + a.y + (b.y - a.y) * part;
        ((MouseAccessor) mc.mouseHandler).film$setX(x * scale);
        ((MouseAccessor) mc.mouseHandler).film$setY(y * scale);
    }

    // ------------------------------------------------------------ what the mixins ask

    public static boolean rolling() {
        return rolling;
    }

    public static boolean nextFrameTicks() {
        boolean tick = frame % 3 == 0;
        if (tick) reply.println("tick " + frame / 3);
        return tick;
    }

    public static float partial() {
        return (frame % 3) / 3f;
    }

    public static double[] camera() {
        if (path == null) return null;
        double[] at = along(path, (double) frame / FPS);
        double[] out = new double[6];
        System.arraycopy(at, 0, out, 0, 6);
        return out;
    }

    public static void afterFrame() {
        Minecraft mc = Minecraft.getInstance();
        if (!rolling || mc.level == null) return;
        take.add(mc);
        frame++;
        if (look != null && mc.player != null) {
            double[] at = along(look, (double) frame / FPS);
            mc.player.setYRot((float) at[0]);
            mc.player.setXRot((float) at[1]);
            mc.player.yRotO = mc.player.getYRot();
            mc.player.xRotO = mc.player.getXRot();
        }
        if (mouse != null) hover(mc, along(mouse, (double) frame / FPS)[0]);
        if (frame >= frames) {
            rolling = false;
            frame = frames - 1;
            take.end();
            return;
        }
        // Never faster than the server's slowed clock, so three frames stay one of its ticks.
        due += (long) (msPerFrame * 1e6);
        long wait = due - System.nanoTime();
        if (wait > 0) {
            try {
                Thread.sleep(wait / 1_000_000, (int) (wait % 1_000_000));
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        } else if (wait < -2_000_000_000L) {
            due = System.nanoTime();
        }
    }

    // ------------------------------------------------------------ paths

    private static double[][] keys(JsonObject o, String name) {
        if (!o.has(name) || o.get(name).isJsonNull()) return null;
        JsonArray rows = o.getAsJsonArray(name);
        double[][] out = new double[rows.size()][];
        for (int i = 0; i < out.length; i++) {
            JsonArray row = rows.get(i).getAsJsonArray();
            out[i] = new double[row.size()];
            for (int j = 0; j < out[i].length; j++) out[i][j] = row.get(j).getAsDouble();
        }
        return out;
    }

    /** A smooth line through the keys (monotone cubic in each column), without the first column, which is seconds. */
    private static double[] along(double[][] keys, double t) {
        int width = keys[0].length - 1;
        double[] out = new double[width];
        int last = keys.length - 1;
        if (last == 0 || t <= keys[0][0]) {
            System.arraycopy(keys[0], 1, out, 0, width);
            return out;
        }
        if (t >= keys[last][0]) {
            System.arraycopy(keys[last], 1, out, 0, width);
            return out;
        }
        int i = 0;
        while (t > keys[i + 1][0]) i++;
        double h = keys[i + 1][0] - keys[i][0];
        double u = (t - keys[i][0]) / h;
        for (int c = 1; c <= width; c++) {
            double p0 = keys[i][c];
            double p1 = keys[i + 1][c];
            double m0 = slope(keys, i, c) * h;
            double m1 = slope(keys, i + 1, c) * h;
            double u2 = u * u;
            double u3 = u2 * u;
            out[c - 1] = (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1;
        }
        return out;
    }

    private static double slope(double[][] k, int i, int c) {
        if (i == 0 || i == k.length - 1) return 0;   // starts and stops gently
        double a = (k[i][c] - k[i - 1][c]) / (k[i][0] - k[i - 1][0]);
        double b = (k[i + 1][c] - k[i][c]) / (k[i + 1][0] - k[i][0]);
        return a * b <= 0 ? 0 : 2 * a * b / (a + b);
    }

    // ------------------------------------------------------------ a take: frames to ffmpeg, in order

    private static final class Take {
        private static final byte[] END = new byte[0];
        private final BlockingQueue<byte[]> queue = new ArrayBlockingQueue<>(24);
        private int asked;
        private int got;
        private boolean ended;

        Take(String file, int width, int height) throws Exception {
            Process ffmpeg = new ProcessBuilder("ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                "-s", width + "x" + height, "-r", String.valueOf(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset",
                "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", file).inheritIO()
                .redirectInput(ProcessBuilder.Redirect.PIPE).start();
            Thread writer = new Thread(() -> {
                boolean whole = true;
                try {
                    OutputStream out = ffmpeg.getOutputStream();
                    for (byte[] f; (f = queue.take()) != END; ) {      // to the end even if ffmpeg dies: a full queue
                        if (whole) whole = write(out, f);               // would hang the game
                    }
                    if (whole) out.close();
                    whole &= ffmpeg.waitFor() == 0;
                } catch (Exception e) {
                    e.printStackTrace();
                    whole = false;
                }
                reply.println((whole ? "done " : "error ffmpeg lost ") + file);
            }, "film-writer");
            writer.start();
        }

        private static boolean write(OutputStream out, byte[] frame) {
            try {
                out.write(frame);
                return true;
            } catch (java.io.IOException e) {
                e.printStackTrace();
                return false;
            }
        }

        void add(Minecraft mc) {
            asked++;
            Screenshot.takeScreenshot(mc.gameRenderer.mainRenderTarget(), this::frame);
        }

        private synchronized void frame(NativeImage image) {
            try (image) {
                ByteBuffer pixels = image.getPixelBytes().duplicate();
                pixels.rewind();
                byte[] copy = new byte[pixels.remaining()];
                pixels.get(copy);
                queue.put(copy);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            got++;
            finish();
        }

        synchronized void end() {
            ended = true;
            finish();
        }

        private void finish() {
            if (!ended || got < asked) return;
            try {
                queue.put(END);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }
}
