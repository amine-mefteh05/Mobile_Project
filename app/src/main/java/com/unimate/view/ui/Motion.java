package com.unimate.view.ui;

import android.animation.ValueAnimator;
import android.content.Context;
import android.provider.Settings;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.Interpolator;
import android.view.animation.PathInterpolator;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.recyclerview.widget.DefaultItemAnimator;
import androidx.recyclerview.widget.RecyclerView;

/**
 * UniMate motion tokens and small, reusable choreography.
 *
 * Rules (shared with res/anim, res/animator and res/interpolator):
 *  - Entering / responding: strong ease-out. Moving on screen: strong ease-in-out.
 *  - UI motion stays under 300ms; screens and sheets may take up to ~360ms.
 *  - Exits are faster than entrances.
 *  - Only transform and alpha are animated.
 *  - Every animation sets its final state explicitly, so interrupting it never leaves a view
 *    half-faded. Nothing here blocks input.
 *  - Reduced motion (system "Remove animations" / animator scale 0): no movement, final state
 *    applied immediately.
 */
public final class Motion {

    private Motion() {}

    // ------------------------------------------------------------------ Tokens

    public static final Interpolator EASE_OUT = new PathInterpolator(0.23f, 1f, 0.32f, 1f);
    public static final Interpolator EASE_IN_OUT = new PathInterpolator(0.77f, 0f, 0.175f, 1f);
    /** Gentle overshoot for small "it worked" confirmations (checkbox, star). */
    public static final Interpolator POP = new PathInterpolator(0.34f, 1.45f, 0.64f, 1f);

    public static final long PRESS = 120;
    public static final long SHORT = 180;
    public static final long MEDIUM = 240;
    public static final long LONG = 320;

    /** Non-uniform stagger: early items are spaced wider, later ones compress so the group lands together. */
    private static final long[] STAGGER = {0, 45, 80, 110, 135, 155, 170, 182, 192, 200};

    // ------------------------------------------------------------------ Reduced motion

    /**
     * True when the user turned animations off (Developer options or Accessibility
     * "Remove animations", both set the animator duration scale to 0).
     */
    public static boolean reduced(@Nullable Context context) {
        if (!ValueAnimator.areAnimatorsEnabled()) return true;
        if (context == null) return false;
        try {
            float scale = Settings.Global.getFloat(context.getContentResolver(),
                    Settings.Global.ANIMATOR_DURATION_SCALE, 1f);
            return scale == 0f;
        } catch (Exception e) {
            return false;
        }
    }

    // ------------------------------------------------------------------ Entrances

    /**
     * Staggered entrance for a screen's top-level blocks: each visible child fades up 12dp.
     * Use for rare moments (first open of a screen), not for every refresh.
     */
    public static void staggerChildren(@NonNull ViewGroup container) {
        if (reduced(container.getContext())) return;
        float rise = UiKit.dp(container.getContext(), 12);
        int shown = 0;
        for (int i = 0; i < container.getChildCount(); i++) {
            View child = container.getChildAt(i);
            if (child.getVisibility() != View.VISIBLE) continue;
            long delay = STAGGER[Math.min(shown, STAGGER.length - 1)];
            child.animate().cancel();
            child.setAlpha(0f);
            child.setTranslationY(rise);
            child.animate()
                    .alpha(1f)
                    .translationY(0f)
                    .setStartDelay(delay)
                    .setDuration(LONG)
                    .setInterpolator(EASE_OUT)
                    .withLayer()
                    .start();
            shown++;
        }
    }

    /** Fades a newly shown view (empty state, banner) up into place. */
    public static void reveal(@Nullable View view) {
        if (view == null) return;
        view.animate().cancel();
        if (reduced(view.getContext())) {
            view.setAlpha(1f);
            view.setTranslationY(0f);
            return;
        }
        view.setAlpha(0f);
        view.setTranslationY(UiKit.dp(view.getContext(), 8));
        view.animate().alpha(1f).translationY(0f)
                .setStartDelay(0).setDuration(MEDIUM).setInterpolator(EASE_OUT).start();
    }

    /**
     * Shows or hides a view; showing reveals it, hiding is instant (exits should never hold the
     * user up). Avoids re-animating when the visibility does not change.
     */
    public static void setShown(@Nullable View view, boolean shown) {
        if (view == null) return;
        boolean wasShown = view.getVisibility() == View.VISIBLE;
        if (shown && !wasShown) {
            view.setVisibility(View.VISIBLE);
            reveal(view);
        } else if (!shown && wasShown) {
            view.animate().cancel();
            view.setAlpha(1f);
            view.setTranslationY(0f);
            view.setVisibility(View.GONE);
        }
    }

    /**
     * Content swap with direction: the old content is assumed replaced already; the new content
     * slides in 16dp from the side it logically comes from (+1 = from the right / "later",
     * -1 = from the left / "earlier"), keeping spatial continuity for day and tab changes.
     */
    public static void slideInFrom(@Nullable View view, int direction) {
        if (view == null) return;
        view.animate().cancel();
        if (reduced(view.getContext())) {
            view.setAlpha(1f);
            view.setTranslationX(0f);
            return;
        }
        view.setAlpha(0f);
        view.setTranslationX(UiKit.dp(view.getContext(), 16) * Math.signum(direction));
        view.animate().alpha(1f).translationX(0f)
                .setStartDelay(0).setDuration(MEDIUM).setInterpolator(EASE_OUT).start();
    }

    // ------------------------------------------------------------------ Feedback

    /** A small confirming pop (0.85 → 1 with slight overshoot). For toggles the user just tapped. */
    public static void pop(@Nullable View view) {
        if (view == null || reduced(view.getContext())) return;
        view.animate().cancel();
        view.setScaleX(0.85f);
        view.setScaleY(0.85f);
        view.animate().scaleX(1f).scaleY(1f)
                .setStartDelay(0).setDuration(MEDIUM).setInterpolator(POP).start();
    }

    /** Animates a view to a target alpha (used to quiet a completed row). */
    public static void fadeTo(@Nullable View view, float alpha) {
        if (view == null) return;
        view.animate().cancel();
        if (reduced(view.getContext())) {
            view.setAlpha(alpha);
            return;
        }
        view.animate().alpha(alpha).setStartDelay(0).setDuration(SHORT).setInterpolator(EASE_OUT).start();
    }

    /** Applies the press-scale animator to views that are not styled through the theme. */
    public static void pressable(@Nullable View view) {
        if (view == null) return;
        view.setStateListAnimator(android.animation.AnimatorInflater.loadStateListAnimator(
                view.getContext(), com.unimate.R.animator.press_scale));
    }

    // ------------------------------------------------------------------ Lists

    /**
     * List item animator with UniMate timings: additions fade in, removals leave faster,
     * moves glide. Change animations are disabled so in-place rebinds (e.g. a star toggle)
     * do not cross-fade the whole row.
     */
    public static void tuneList(@NonNull RecyclerView list) {
        DefaultItemAnimator animator = new DefaultItemAnimator();
        animator.setAddDuration(MEDIUM);
        animator.setRemoveDuration(SHORT - 30);
        animator.setMoveDuration(LONG - 40);
        animator.setChangeDuration(SHORT);
        animator.setSupportsChangeAnimations(false);
        list.setItemAnimator(reduced(list.getContext()) ? null : animator);
    }

    /**
     * One-shot staggered entrance for the rows currently laid out in a list. Call after setting
     * an adapter for the first time on a screen.
     */
    public static void enterList(@NonNull RecyclerView list) {
        if (reduced(list.getContext())) return;
        list.post(() -> {
            float rise = UiKit.dp(list.getContext(), 10);
            for (int i = 0; i < list.getChildCount(); i++) {
                View row = list.getChildAt(i);
                long delay = STAGGER[Math.min(i, STAGGER.length - 1)];
                row.animate().cancel();
                row.setAlpha(0f);
                row.setTranslationY(rise);
                row.animate().alpha(1f).translationY(0f)
                        .setStartDelay(delay).setDuration(LONG).setInterpolator(EASE_OUT).start();
            }
        });
    }
}
