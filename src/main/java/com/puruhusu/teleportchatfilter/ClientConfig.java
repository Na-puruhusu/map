package com.puruhusu.teleportchatfilter;

import net.minecraftforge.common.ForgeConfigSpec;

import java.util.List;

public final class ClientConfig {
    private static final ForgeConfigSpec.Builder BUILDER = new ForgeConfigSpec.Builder();

    public static final ForgeConfigSpec.BooleanValue ENABLED = BUILDER
            .comment("Enable or disable all Teleport Chat Filter features.")
            .define("enabled", true);

    public static final ForgeConfigSpec.BooleanValue HIDE_COMMAND_ECHO = BUILDER
            .comment("Hide chat messages that echo the exact command sent by Xaero's teleport feature.")
            .define("hideCommandEcho", true);

    public static final ForgeConfigSpec.BooleanValue HIDE_VANILLA_TELEPORT_SUCCESS = BUILDER
            .comment("Hide vanilla commands.teleport.success.* feedback after a Xaero teleport.")
            .define("hideVanillaTeleportSuccess", true);

    public static final ForgeConfigSpec.ConfigValue<List<? extends String>> EXTRA_SUCCESS_MESSAGE_TEXT = BUILDER
            .comment(
                    "Optional literal fragments for server/plugin-specific teleport success messages.",
                    "Only checked briefly after a command sent by Xaero's teleport feature."
            )
            .defineListAllowEmpty("extraSuccessMessageText", List.of(), value -> value instanceof String);

    public static final ForgeConfigSpec SPEC = BUILDER.build();

    private ClientConfig() {
    }
}
