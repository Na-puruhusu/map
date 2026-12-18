package com.napuruhusu.ww2arms.client;

import net.minecraft.client.KeyMapping;
import org.lwjgl.glfw.GLFW;

public final class GunKeys {
    private GunKeys() {
    }

    public static final KeyMapping RELOAD =
            new KeyMapping("key.ww2arms.reload", GLFW.GLFW_KEY_R, "key.categories.ww2arms");

    public static final KeyMapping INSPECT =
            new KeyMapping("key.ww2arms.inspect", GLFW.GLFW_KEY_G, "key.categories.ww2arms");
}
