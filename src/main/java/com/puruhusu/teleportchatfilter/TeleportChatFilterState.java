package com.puruhusu.teleportchatfilter;

import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Iterator;
import java.util.Locale;

public final class TeleportChatFilterState {
    private static final Object LOCK = new Object();
    private static final Deque<PendingTeleport> PENDING = new ArrayDeque<>();
    private static final long RESPONSE_WINDOW_NANOS = 6_000_000_000L;
    private static final int MAX_PENDING = 8;

    private TeleportChatFilterState() {
    }

    /**
     * Called from ClientPacketListener mixins. A request is tracked only when the
     * original call stack contains Xaero's MapTeleporter.teleport method.
     */
    public static void trackIfXaeroTeleport(final String command) {
        if (!isXaeroTeleportCall() || !ClientConfig.ENABLED.get() || command == null) {
            return;
        }

        final String normalizedCommand = normalize(command);
        if (normalizedCommand.isEmpty()) {
            return;
        }

        final boolean hideEcho = ClientConfig.HIDE_COMMAND_ECHO.get();
        final boolean hideSuccess = ClientConfig.HIDE_VANILLA_TELEPORT_SUCCESS.get()
                || !ClientConfig.EXTRA_SUCCESS_MESSAGE_TEXT.get().isEmpty();
        if (!hideEcho && !hideSuccess) {
            return;
        }

        final long now = System.nanoTime();
        synchronized (LOCK) {
            purgeExpired(now);

            // MapTeleporter may first try an unsigned command and immediately fall
            // back to a signed command. Treat those two calls as one teleport.
            final PendingTeleport previous = PENDING.peekLast();
            if (previous != null
                    && previous.command.equals(normalizedCommand)
                    && now - previous.createdAtNanos < 250_000_000L) {
                previous.expiresAtNanos = now + RESPONSE_WINDOW_NANOS;
                return;
            }

            PENDING.addLast(new PendingTeleport(
                    normalizedCommand,
                    now,
                    now + RESPONSE_WINDOW_NANOS,
                    hideEcho,
                    hideSuccess
            ));

            while (PENDING.size() > MAX_PENDING) {
                PENDING.removeFirst();
            }
        }
    }

    public static boolean shouldSuppress(final Component message) {
        if (message == null || !ClientConfig.ENABLED.get()) {
            return false;
        }

        final String plainText = normalize(message.getString());
        if (plainText.isEmpty()) {
            return false;
        }

        final long now = System.nanoTime();
        synchronized (LOCK) {
            purgeExpired(now);

            if (ClientConfig.HIDE_COMMAND_ECHO.get()) {
                for (PendingTeleport pending : PENDING) {
                    if (pending.hideCommandEcho && echoesCommand(plainText, pending.command)) {
                        pending.hideCommandEcho = false;
                        removeCompleted();
                        return true;
                    }
                }
            }

            if (ClientConfig.HIDE_VANILLA_TELEPORT_SUCCESS.get() && hasVanillaTeleportSuccessKey(message)) {
                for (PendingTeleport pending : PENDING) {
                    if (pending.hideSuccessMessage) {
                        pending.hideSuccessMessage = false;
                        removeCompleted();
                        return true;
                    }
                }
            }

            final String lowerText = plainText.toLowerCase(Locale.ROOT);
            for (String fragment : ClientConfig.EXTRA_SUCCESS_MESSAGE_TEXT.get()) {
                final String normalizedFragment = normalize(fragment).toLowerCase(Locale.ROOT);
                if (normalizedFragment.isEmpty() || !lowerText.contains(normalizedFragment)) {
                    continue;
                }

                for (PendingTeleport pending : PENDING) {
                    if (pending.hideSuccessMessage) {
                        pending.hideSuccessMessage = false;
                        removeCompleted();
                        return true;
                    }
                }
            }
        }

        return false;
    }

    private static boolean isXaeroTeleportCall() {
        for (StackTraceElement frame : Thread.currentThread().getStackTrace()) {
            if ("xaero.map.teleport.MapTeleporter".equals(frame.getClassName())
                    && "teleport".equals(frame.getMethodName())) {
                return true;
            }
        }
        return false;
    }

    private static boolean echoesCommand(final String message, final String command) {
        return containsWithBoundaries(message, command)
                || containsWithBoundaries(message, "/" + command);
    }

    private static boolean containsWithBoundaries(final String text, final String token) {
        if (token.isEmpty()) {
            return false;
        }

        int index = text.indexOf(token);
        while (index >= 0) {
            final int end = index + token.length();
            final boolean leftBoundary = index == 0
                    || Character.isWhitespace(text.charAt(index - 1))
                    || text.charAt(index - 1) == ':';
            final boolean rightBoundary = end == text.length()
                    || Character.isWhitespace(text.charAt(end))
                    || text.charAt(end) == '.'
                    || text.charAt(end) == ',';
            if (leftBoundary && rightBoundary) {
                return true;
            }
            index = text.indexOf(token, index + 1);
        }
        return false;
    }

    private static boolean hasVanillaTeleportSuccessKey(final Component component) {
        if (component.getContents() instanceof TranslatableContents translatable
                && translatable.getKey().startsWith("commands.teleport.success.")) {
            return true;
        }

        for (Component sibling : component.getSiblings()) {
            if (hasVanillaTeleportSuccessKey(sibling)) {
                return true;
            }
        }
        return false;
    }

    private static String normalize(final String value) {
        return value == null ? "" : value.trim().replaceAll("\\s+", " ");
    }

    private static void purgeExpired(final long now) {
        while (!PENDING.isEmpty() && PENDING.peekFirst().expiresAtNanos < now) {
            PENDING.removeFirst();
        }
    }

    private static void removeCompleted() {
        final Iterator<PendingTeleport> iterator = PENDING.iterator();
        while (iterator.hasNext()) {
            final PendingTeleport pending = iterator.next();
            if (!pending.hideCommandEcho && !pending.hideSuccessMessage) {
                iterator.remove();
            }
        }
    }

    private static final class PendingTeleport {
        private final String command;
        private final long createdAtNanos;
        private long expiresAtNanos;
        private boolean hideCommandEcho;
        private boolean hideSuccessMessage;

        private PendingTeleport(
                final String command,
                final long createdAtNanos,
                final long expiresAtNanos,
                final boolean hideCommandEcho,
                final boolean hideSuccessMessage
        ) {
            this.command = command;
            this.createdAtNanos = createdAtNanos;
            this.expiresAtNanos = expiresAtNanos;
            this.hideCommandEcho = hideCommandEcho;
            this.hideSuccessMessage = hideSuccessMessage;
        }
    }
}
