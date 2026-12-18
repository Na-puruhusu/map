package com.napuruhusu.ww2arms.audio;

/**
 * Which sound set a gun uses and how far-away shots are classified. Sound event names must
 * exist in ModSounds / tools/gen_sounds.py ("shot_rifle", "shot_rifle_mid", "shot_rifle_far", ...).
 */
public final class GunSounds {
    private GunSounds() {
    }

    /** Distance (blocks) below which the full "close" recording is used. */
    public static final double CLOSE_RANGE = 35.0D;
    /** Distance below which the "mid" recording is used; beyond it the "far" one. */
    public static final double MID_RANGE = 120.0D;

    /** Speed of sound and of a rifle bullet, in blocks (metres) per second. */
    public static final double SOUND_SPEED = 343.0D;
    public static final double BULLET_SPEED = 850.0D;

    public static String profile(String gunId) {
        return switch (gunId) {
            case "m1_garand" -> "garand";
            default -> "rifle";
        };
    }

    /** Sound event name of the muzzle report for a listener at the given distance. */
    public static String reportName(String gunId, double distance) {
        String base = "shot_" + profile(gunId);
        if (distance < CLOSE_RANGE) {
            return base;
        }
        return distance < MID_RANGE ? base + "_mid" : base + "_far";
    }
}
