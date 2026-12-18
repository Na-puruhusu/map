package com.napuruhusu.ww2arms.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Animation clips for one gun, parsed from gunmodels/&lt;id&gt;.anim.json. Evaluation mirrors
 * eval_channel() in tools/gunlib.py (the previews in docs/preview use that code).
 */
public final class GunAnimationData {

    private static final class Key {
        final float t;
        final float[] v;
        final String ease;

        Key(float t, float[] v, String ease) {
            this.t = t;
            this.v = v;
            this.ease = ease;
        }
    }

    private static final class Channels {
        Key[] pos;
        Key[] rot;
        Key[] scale;
    }

    public static final class Cue {
        public final float t;
        public final String sound;

        Cue(float t, String sound) {
            this.t = t;
            this.sound = sound;
        }
    }

    public static final class Clip {
        public final float length;
        public final boolean loop;
        private final Map<Integer, Channels> bones = new HashMap<>();
        public final List<Cue> cues = new ArrayList<>();

        Clip(float length, boolean loop) {
            this.length = length;
            this.loop = loop;
        }

        /** Writes this clip's channels at time t (seconds) over the given pose. */
        public void apply(GunPose pose, float t) {
            if (loop && length > 0F) {
                t = t % length;
            }
            float[] tmp = new float[3];
            for (Map.Entry<Integer, Channels> e : bones.entrySet()) {
                int i = e.getKey();
                Channels c = e.getValue();
                if (c.pos != null) {
                    eval(c.pos, t, tmp);
                    System.arraycopy(tmp, 0, pose.pos, i * 3, 3);
                }
                if (c.rot != null) {
                    eval(c.rot, t, tmp);
                    System.arraycopy(tmp, 0, pose.rot, i * 3, 3);
                }
                if (c.scale != null) {
                    eval(c.scale, t, tmp);
                    System.arraycopy(tmp, 0, pose.scale, i * 3, 3);
                }
            }
        }
    }

    private final Map<String, Clip> clips = new HashMap<>();

    public boolean has(String name) {
        return clips.containsKey(name);
    }

    public Clip clip(String name) {
        Clip c = clips.get(name);
        if (c == null) {
            throw new IllegalStateException("gun animation has no clip '" + name + "'");
        }
        return c;
    }

    private static float ease(String kind, float f) {
        switch (kind) {
            case "linear":
                return f;
            case "in":
                return f * f;
            case "out":
                return 1F - (1F - f) * (1F - f);
            default: // "smooth"
                return f * f * (3F - 2F * f);
        }
    }

    private static void eval(Key[] keys, float t, float[] out) {
        if (t <= keys[0].t) {
            System.arraycopy(keys[0].v, 0, out, 0, 3);
            return;
        }
        for (int i = 0; i + 1 < keys.length; i++) {
            Key a = keys[i];
            Key b = keys[i + 1];
            if (t < b.t) {
                if (b.ease.equals("step")) {
                    System.arraycopy(a.v, 0, out, 0, 3);
                    return;
                }
                float f = b.t > a.t ? (t - a.t) / (b.t - a.t) : 1F;
                f = ease(b.ease, f);
                for (int k = 0; k < 3; k++) {
                    out[k] = a.v[k] * (1F - f) + b.v[k] * f;
                }
                return;
            }
        }
        System.arraycopy(keys[keys.length - 1].v, 0, out, 0, 3);
    }

    private static Key[] parseKeys(JsonArray arr) {
        Key[] keys = new Key[arr.size()];
        for (int i = 0; i < keys.length; i++) {
            JsonArray k = arr.get(i).getAsJsonArray();
            keys[i] = new Key(k.get(0).getAsFloat(), GunModelData.floats(k.get(1).getAsJsonArray()),
                    k.get(2).getAsString());
        }
        return keys;
    }

    public static GunAnimationData parse(JsonObject root, GunModelData model) {
        GunAnimationData data = new GunAnimationData();
        for (Map.Entry<String, JsonElement> ce : root.getAsJsonObject("clips").entrySet()) {
            JsonObject co = ce.getValue().getAsJsonObject();
            Clip clip = new Clip(co.get("length").getAsFloat(), co.get("loop").getAsBoolean());
            for (Map.Entry<String, JsonElement> be : co.getAsJsonObject("bones").entrySet()) {
                Integer idx = model.boneIndex.get(be.getKey());
                if (idx == null) {
                    throw new IllegalStateException("clip " + ce.getKey() + " uses unknown bone " + be.getKey());
                }
                JsonObject ch = be.getValue().getAsJsonObject();
                Channels c = new Channels();
                if (ch.has("pos")) {
                    c.pos = parseKeys(ch.getAsJsonArray("pos"));
                }
                if (ch.has("rot")) {
                    c.rot = parseKeys(ch.getAsJsonArray("rot"));
                }
                if (ch.has("scale")) {
                    c.scale = parseKeys(ch.getAsJsonArray("scale"));
                }
                clip.bones.put(idx, c);
            }
            JsonObject cues = root.getAsJsonObject("cues");
            if (cues != null && cues.has(ce.getKey())) {
                for (JsonElement cu : cues.getAsJsonArray(ce.getKey())) {
                    JsonObject o = cu.getAsJsonObject();
                    clip.cues.add(new Cue(o.get("t").getAsFloat(), o.get("sound").getAsString()));
                }
            }
            data.clips.put(ce.getKey(), clip);
        }
        return data;
    }
}
