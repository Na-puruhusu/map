package com.napuruhusu.ww2arms.client;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import com.napuruhusu.ww2arms.Ww2Arms;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import org.slf4j.Logger;

import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

/** Lazily loads and caches gun models; cleared on every resource reload (F3+T). */
public final class GunAssets implements ResourceManagerReloadListener {
    public static final GunAssets INSTANCE = new GunAssets();
    private static final Logger LOGGER = LogUtils.getLogger();

    public static final class Entry {
        public final GunModelData model;
        public final GunAnimationData anim;

        Entry(GunModelData model, GunAnimationData anim) {
            this.model = model;
            this.anim = anim;
        }
    }

    /** null value = tried and there is no 3D model for this gun (use the normal item model). */
    private final Map<String, Entry> cache = new HashMap<>();
    private final Map<String, Boolean> missing = new HashMap<>();

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        cache.clear();
        missing.clear();
    }

    /** @return the model for a gun id, or null if the gun has none (or it failed to load). */
    public Entry get(String gunId, ResourceManager manager) {
        Entry e = cache.get(gunId);
        if (e != null) {
            return e;
        }
        if (missing.containsKey(gunId)) {
            return null;
        }
        ResourceLocation modelLoc = new ResourceLocation(Ww2Arms.MODID, "gunmodels/" + gunId + ".json");
        ResourceLocation animLoc = new ResourceLocation(Ww2Arms.MODID, "gunmodels/" + gunId + ".anim.json");
        if (manager.getResource(modelLoc).isEmpty()) {
            missing.put(gunId, Boolean.TRUE);
            return null;
        }
        try {
            GunModelData model = GunModelData.parse(readJson(manager, modelLoc), Ww2Arms.MODID);
            GunAnimationData anim = GunAnimationData.parse(readJson(manager, animLoc), model);
            e = new Entry(model, anim);
            cache.put(gunId, e);
            return e;
        } catch (IOException | RuntimeException ex) {
            LOGGER.error("Failed to load gun model {}", gunId, ex);
            missing.put(gunId, Boolean.TRUE);
            return null;
        }
    }

    private static JsonObject readJson(ResourceManager manager, ResourceLocation loc) throws IOException {
        Optional<Resource> res = manager.getResource(loc);
        if (res.isEmpty()) {
            throw new IOException("missing resource " + loc);
        }
        try (InputStreamReader r = new InputStreamReader(res.get().open(), StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(r).getAsJsonObject();
        }
    }
}
