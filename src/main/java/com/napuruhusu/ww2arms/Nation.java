package com.napuruhusu.ww2arms;

/**
 * Playable nations (factions). The list is an assumption of "7 great powers" and
 * is easy to change: add or remove a constant, then regenerate assets.
 * Declaration order is the order used in the creative tab.
 */
public enum Nation {
    USA("usa"),
    GERMANY("germany"),
    USSR("ussr"),
    UK("uk"),
    JAPAN("japan"),
    ITALY("italy"),
    FRANCE("france");

    private final String id;

    Nation(String id) {
        this.id = id;
    }

    public String getId() {
        return id;
    }

    /** Language key, e.g. "nation.ww2arms.usa". */
    public String getTranslationKey() {
        return "nation." + Ww2Arms.MODID + "." + id;
    }
}
