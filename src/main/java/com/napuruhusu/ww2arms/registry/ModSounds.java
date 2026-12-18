package com.napuruhusu.ww2arms.registry;

import com.napuruhusu.ww2arms.Ww2Arms;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Sound events. Names match assets/ww2arms/sounds.json and tools/gen_sounds.py.
 * The kar98k animation cues ("bolt_open", ...) refer to these names.
 */
public final class ModSounds {
    private ModSounds() {
    }

    public static final DeferredRegister<SoundEvent> SOUNDS =
            DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, Ww2Arms.MODID);

    private static final Map<String, RegistryObject<SoundEvent>> BY_NAME = new LinkedHashMap<>();

    static {
        for (String name : new String[]{
                "shot_rifle", "shot_rifle_mid", "shot_rifle_far",
                "shot_garand", "shot_garand_mid", "shot_garand_far",
                "bullet_crack", "bullet_whiz", "impact_ricochet", "tail_small", "tail_large", "tinnitus",
                "bolt_open", "bolt_close", "clip_load", "round_push", "dry_click", "brass_drop", "draw",
                "garand_ping", "garand_bolt", "garand_clip_in", "garand_release"}) {
            BY_NAME.put(name, SOUNDS.register(name, () ->
                    SoundEvent.createVariableRangeEvent(new ResourceLocation(Ww2Arms.MODID, name))));
        }
    }

    /** @throws IllegalArgumentException for an unknown name, so typos fail loudly. */
    public static SoundEvent get(String name) {
        RegistryObject<SoundEvent> ro = BY_NAME.get(name);
        if (ro == null) {
            throw new IllegalArgumentException("Unknown sound: " + name);
        }
        return ro.get();
    }

    public static boolean exists(String name) {
        return BY_NAME.containsKey(name);
    }
}
