package com.napuruhusu.ww2arms;

import net.minecraftforge.common.ForgeConfigSpec;

/**
 * Client-only options (config/ww2arms-client.toml). Values may only be read once the config
 * has loaded, i.e. from client events, never from static initialisers.
 */
public final class ClientConfig {
    private ClientConfig() {
    }

    public static final ForgeConfigSpec SPEC;

    // camera
    public static final ForgeConfigSpec.BooleanValue CAMERA_EFFECTS;
    public static final ForgeConfigSpec.BooleanValue REDUCE_MOTION;
    public static final ForgeConfigSpec.DoubleValue CAMERA_INTENSITY;
    public static final ForgeConfigSpec.DoubleValue SHOT_KICK;
    public static final ForgeConfigSpec.DoubleValue STRAFE_LEAN;
    public static final ForgeConfigSpec.DoubleValue LANDING_DIP;
    public static final ForgeConfigSpec.DoubleValue BREATHING_SWAY;
    public static final ForgeConfigSpec.DoubleValue HEAD_BOB;
    public static final ForgeConfigSpec.DoubleValue FORWARD_LEAN;
    public static final ForgeConfigSpec.DoubleValue TURN_LEAN;
    public static final ForgeConfigSpec.DoubleValue JUMP_SWAY;
    public static final ForgeConfigSpec.DoubleValue HURT_SHAKE;
    public static final ForgeConfigSpec.DoubleValue IDLE_SWAY;
    public static final ForgeConfigSpec.BooleanValue SLOW_WHILE_AIMING;
    public static final ForgeConfigSpec.BooleanValue SUPPRESSION_VIGNETTE;

    // graphics
    public static final ForgeConfigSpec.BooleanValue PBR_SHADER;

    // audio
    public static final ForgeConfigSpec.BooleanValue BALLISTIC_AUDIO;
    public static final ForgeConfigSpec.BooleanValue ROOM_REVERB;
    public static final ForgeConfigSpec.BooleanValue IMPACT_EFFECTS;

    static {
        ForgeConfigSpec.Builder b = new ForgeConfigSpec.Builder();

        b.comment("Camera effects").push("camera");
        CAMERA_EFFECTS = b.comment("Master switch for all camera movement added by this mod.")
                .define("enabled", true);
        REDUCE_MOTION = b.comment("Accessibility: removes shake, sway, roll and FOV pulses (keeps the aim recoil).")
                .define("reduceMotion", false);
        CAMERA_INTENSITY = b.comment("Overall strength of all camera effects (0 = none, 1 = default, 2 = double).")
                .defineInRange("intensity", 1.0D, 0.0D, 2.0D);
        SHOT_KICK = b.comment("Visual camera kick per shot (does not change where the shot goes).")
                .defineInRange("shotKick", 1.0D, 0.0D, 3.0D);
        STRAFE_LEAN = b.comment("Camera roll when moving sideways, in degrees at full speed. Negative values tilt the other way.")
                .defineInRange("strafeLean", 0.9D, -4.0D, 4.0D);
        LANDING_DIP = b.comment("Camera dip when landing from a fall.")
                .defineInRange("landingDip", 1.0D, 0.0D, 3.0D);
        BREATHING_SWAY = b.comment("Slow aim sway while aiming down the sights; crouch halves it.")
                .defineInRange("breathingSway", 1.0D, 0.0D, 3.0D);
        HEAD_BOB = b.comment("Head bob while walking/sprinting (nod, sway and roll per step). Works with or without a gun. "
                        + "If vanilla 'View Bobbing' is also on, half of this is used.")
                .defineInRange("headBob", 1.0D, 0.0D, 3.0D);
        FORWARD_LEAN = b.comment("Camera pitches forward a little when moving forward (and back when moving backward).")
                .defineInRange("forwardLean", 1.0D, 0.0D, 3.0D);
        TURN_LEAN = b.comment("Camera rolls into fast mouse turns. Negative values tilt the other way.")
                .defineInRange("turnLean", 1.0D, -3.0D, 3.0D);
        JUMP_SWAY = b.comment("Camera kick on take-off, crouch and air pitch while jumping/falling.")
                .defineInRange("jumpSway", 1.0D, 0.0D, 3.0D);
        HURT_SHAKE = b.comment("Directional camera flinch when you take damage.")
                .defineInRange("hurtShake", 1.0D, 0.0D, 3.0D);
        IDLE_SWAY = b.comment("Very slow breathing sway while standing still.")
                .defineInRange("idleSway", 1.0D, 0.0D, 3.0D);
        SLOW_WHILE_AIMING = b.comment("Move slower while aiming down the sights.")
                .define("slowWhileAiming", true);
        SUPPRESSION_VIGNETTE = b.comment("Darken the screen edges when bullets pass close by.")
                .define("suppressionVignette", true);
        b.pop();

        b.comment("Graphics").push("graphics");
        PBR_SHADER = b.comment("Realistic metal/wood shading (reflections, normal maps) for the first-person gun. "
                        + "Turn off if the gun looks wrong or on very weak GPUs. Automatically off with Iris/Oculus.")
                .define("pbrShader", true);
        b.pop();

        b.comment("Audio").push("audio");
        BALLISTIC_AUDIO = b.comment("Shots heard from afar arrive late (speed of sound), with a bullet crack and distance-dependent tone.")
                .define("ballisticAudio", true);
        ROOM_REVERB = b.comment("Add an echo tail to shots that depends on how enclosed your surroundings are.")
                .define("roomReverb", true);
        IMPACT_EFFECTS = b.comment("Dust particles and ricochet sounds where bullets land.")
                .define("impactEffects", true);
        b.pop();

        SPEC = b.build();
    }

    /** Overall multiplier: 0 when camera effects are off or reduced motion is on. */
    public static float motionScale() {
        if (!CAMERA_EFFECTS.get() || REDUCE_MOTION.get()) {
            return 0F;
        }
        return CAMERA_INTENSITY.get().floatValue();
    }
}
