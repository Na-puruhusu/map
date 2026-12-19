package com.napuruhusu.ww2arms.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.resources.ResourceLocation;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Geometry of one gun, parsed from assets/ww2arms/gunmodels/&lt;id&gt;.json
 * (written by tools/gen_gun_models.py; the format is described in tools/gunlib.py).
 * Units are millimetres; +X right, +Y up, -Z forward (muzzle).
 */
public final class GunModelData {

    public static final class Bone {
        public final String name;
        public final int parent; // index into bones, -1 for none
        public final float px, py, pz;
        public final boolean emissive;
        public final boolean hidden; // scale 0 unless an animation sets the scale channel
        public final boolean arm; // this bone or an ancestor is an "arm_*" bone
        /**
         * Each quad: 4 vertices of (x, y, z, u, v) in pixels, the face normal (3), then optionally
         * 4 smooth vertex normals (12) and the tangent (3) with its handedness (1): 23 or 39 floats.
         */
        public final float[][] quads;

        Bone(String name, int parent, float[] pivot, boolean emissive, boolean hidden, boolean arm,
             float[][] quads) {
            this.name = name;
            this.parent = parent;
            this.px = pivot[0];
            this.py = pivot[1];
            this.pz = pivot[2];
            this.emissive = emissive;
            this.hidden = hidden;
            this.arm = arm;
            this.quads = quads;
        }
    }

    public static final class View {
        public final float[] pos = new float[3];
        public final float[] rot = new float[3];
        public float scale = 1.0F;
    }

    public final ResourceLocation texture;
    public final int texWidth;
    public final int texHeight;
    public final List<Bone> bones;
    public final Map<String, Integer> boneIndex;
    public final Map<String, View> views;

    private GunModelData(ResourceLocation texture, int texWidth, int texHeight, List<Bone> bones,
                         Map<String, Integer> boneIndex, Map<String, View> views) {
        this.texture = texture;
        this.texWidth = texWidth;
        this.texHeight = texHeight;
        this.bones = bones;
        this.boneIndex = boneIndex;
        this.views = views;
    }

    public View view(String name) {
        View v = views.get(name);
        if (v == null) {
            throw new IllegalStateException("gun model has no view '" + name + "'");
        }
        return v;
    }

    static float[] floats(JsonArray a) {
        float[] out = new float[a.size()];
        for (int i = 0; i < out.length; i++) {
            out[i] = a.get(i).getAsFloat();
        }
        return out;
    }

    public static GunModelData parse(JsonObject root, String modid) {
        String texturePath = root.get("texture").getAsString();
        ResourceLocation texture = new ResourceLocation(modid, texturePath);
        JsonArray texSize = root.getAsJsonArray("texSize");

        List<Bone> bones = new ArrayList<>();
        Map<String, Integer> index = new HashMap<>();
        for (JsonElement el : root.getAsJsonArray("bones")) {
            JsonObject b = el.getAsJsonObject();
            String name = b.get("name").getAsString();
            int parent = -1;
            if (!b.get("parent").isJsonNull()) {
                Integer p = index.get(b.get("parent").getAsString());
                if (p == null) { // the exporter writes parents first
                    throw new IllegalStateException("bone " + name + " listed before its parent");
                }
                parent = p;
            }
            boolean arm = name.startsWith("arm_") || (parent >= 0 && bones.get(parent).arm);
            JsonArray qa = b.getAsJsonArray("quads");
            float[][] quads = new float[qa.size()][];
            for (int i = 0; i < quads.length; i++) {
                quads[i] = floats(qa.get(i).getAsJsonArray());
                if (quads[i].length != 23 && quads[i].length != 39) {
                    throw new IllegalStateException("bad quad in bone " + name);
                }
            }
            index.put(name, bones.size());
            bones.add(new Bone(name, parent, floats(b.getAsJsonArray("pivot")),
                    b.get("emissive").getAsBoolean(), b.get("hidden").getAsBoolean(), arm, quads));
        }

        Map<String, View> views = new HashMap<>();
        for (Map.Entry<String, JsonElement> e : root.getAsJsonObject("view").entrySet()) {
            JsonObject v = e.getValue().getAsJsonObject();
            View view = new View();
            System.arraycopy(floats(v.getAsJsonArray("pos")), 0, view.pos, 0, 3);
            System.arraycopy(floats(v.getAsJsonArray("rot")), 0, view.rot, 0, 3);
            if (v.has("scale")) {
                view.scale = v.get("scale").getAsFloat();
            }
            views.put(e.getKey(), view);
        }
        return new GunModelData(texture, texSize.get(0).getAsInt(), texSize.get(1).getAsInt(),
                bones, index, views);
    }
}
