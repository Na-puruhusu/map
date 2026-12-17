package com.napuruhusu.ww2arms.client;

/** Per-bone animation state for one frame (position/rotation/scale offsets). */
public final class GunPose {
    public final float[] pos;
    public final float[] rot; // degrees
    public final float[] scale;
    private final GunModelData model;

    public GunPose(GunModelData model) {
        this.model = model;
        int n = model.bones.size();
        pos = new float[n * 3];
        rot = new float[n * 3];
        scale = new float[n * 3];
        reset();
    }

    /** Rest pose: no offsets; bones flagged "hidden" are invisible. */
    public void reset() {
        java.util.Arrays.fill(pos, 0F);
        java.util.Arrays.fill(rot, 0F);
        for (int i = 0; i < model.bones.size(); i++) {
            float s = model.bones.get(i).hidden ? 0F : 1F;
            scale[i * 3] = s;
            scale[i * 3 + 1] = s;
            scale[i * 3 + 2] = s;
        }
    }
}
