package in.drivesafe.app;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.view.View;
import android.view.animation.LinearInterpolator;

/**
 * The Orion sphere drawn natively for the floating bubble and card, layer for layer like the app's sphere
 * (src/app/app.css `.or-ball`): the indigo glass ball lit from the top left, a slowly turning nebula of violet, sky
 * blue and pink, fine star dust, a soft centre glow, the three glowing belt stars of Orion (they pulse while
 * listening), a shine at the top left and a dark rim at the bottom right.
 */
public class OrionSphereView extends View {
    private static final int[] BALL = { Color.parseColor("#5B54E0"), Color.parseColor("#3A34A8"), Color.parseColor("#241F78"),
        Color.parseColor("#15124D"), Color.parseColor("#0D0B36") };
    private static final float[] BALL_AT = { 0f, 0.3f, 0.6f, 0.85f, 1f };
    /** the nebula: x, y (0..1 of the ball), radius (0..1), colour */
    // the app's nebula layer is 160 % of the ball (inset -30 %): these are its blobs measured on the ball itself
    private static final float[][] NEBULA = { { 0.244f, 0.276f, 0.56f }, { 0.788f, 0.692f, 0.56f }, { 0.436f, 0.82f, 0.44f } };
    private static final int[] NEBULA_COLOR = { Color.argb(242, 139, 92, 246), Color.argb(191, 56, 189, 248), Color.argb(166, 240, 171, 252) };
    private static final float[][] DUST = { { .18f, .30f }, { .76f, .22f }, { .64f, .72f }, { .26f, .78f }, { .84f, .58f }, { .40f, .18f }, { .56f, .86f }, { .12f, .56f } };
    private static final float[][] BELT = { { .30f, .60f }, { .50f, .50f }, { .70f, .40f } };

    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path clip = new Path();
    private float spin = 0f;   // nebula turn, degrees
    private float pulse = 0f;  // 0..1, the belt stars
    private boolean listening = true;
    private ValueAnimator spinAnim, pulseAnim;

    public OrionSphereView(Context c) {
        super(c);
        setLayerType(LAYER_TYPE_SOFTWARE, null); // clipPath + many gradients: drawn once per frame, small view
    }

    /** Listening: the belt stars pulse. Otherwise they rest at a soft glow. */
    public void setListening(boolean on) {
        listening = on;
        invalidate();
    }

    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        spinAnim = ValueAnimator.ofFloat(0f, 360f);
        spinAnim.setDuration(20_000);
        spinAnim.setRepeatCount(ValueAnimator.INFINITE);
        spinAnim.setInterpolator(new LinearInterpolator());
        spinAnim.addUpdateListener(a -> { spin = (float) a.getAnimatedValue(); invalidate(); });
        spinAnim.start();
        pulseAnim = ValueAnimator.ofFloat(0f, 1f, 0f);
        pulseAnim.setDuration(1600);
        pulseAnim.setRepeatCount(ValueAnimator.INFINITE);
        pulseAnim.addUpdateListener(a -> pulse = (float) a.getAnimatedValue());
        pulseAnim.start();
    }

    @Override protected void onDetachedFromWindow() {
        if (spinAnim != null) spinAnim.cancel();
        if (pulseAnim != null) pulseAnim.cancel();
        super.onDetachedFromWindow();
    }

    @Override protected void onDraw(Canvas c) {
        float s = Math.min(getWidth(), getHeight());
        if (s <= 0) return;
        float r = s / 2f, cx = getWidth() / 2f, cy = getHeight() / 2f;
        float left = cx - r, top = cy - r;
        clip.reset();
        clip.addCircle(cx, cy, r, Path.Direction.CW);
        c.save();
        c.clipPath(clip);

        // the ball: lit from the top left
        paint.setShader(new RadialGradient(left + s * 0.46f, top + s * 0.38f, s * 0.75f, BALL, BALL_AT, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, r, paint);

        // the nebula, turning slowly
        c.save();
        c.rotate(spin, cx, cy);
        for (int i = 0; i < NEBULA.length; i++) {
            float nx = left + s * NEBULA[i][0], ny = top + s * NEBULA[i][1], nr = s * NEBULA[i][2];
            paint.setShader(new RadialGradient(nx, ny, nr, new int[] { NEBULA_COLOR[i], Color.argb(0, Color.red(NEBULA_COLOR[i]),
                Color.green(NEBULA_COLOR[i]), Color.blue(NEBULA_COLOR[i])) }, null, Shader.TileMode.CLAMP));
            c.drawCircle(nx, ny, nr, paint);
        }
        c.restore();

        // star dust
        paint.setShader(null);
        paint.setColor(Color.argb(170, 255, 255, 255));
        for (float[] d : DUST) c.drawCircle(left + s * d[0], top + s * d[1], Math.max(1f, s * 0.008f), paint);

        // soft centre glow
        paint.setShader(new RadialGradient(cx, cy, r, new int[] { Color.argb(77, 186, 214, 255), Color.argb(0, 186, 214, 255) },
            new float[] { 0f, 1f }, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, r, paint);

        // the belt stars of Orion, with a halo; they pulse while listening
        float star = s * 0.057f / 2f;
        for (int i = 0; i < BELT.length; i++) {
            float bx = left + s * BELT[i][0], by = top + s * BELT[i][1];
            float k = listening ? 1f + 0.5f * phase(i) : 1f;
            paint.setShader(new RadialGradient(bx, by, star * 4.5f * k, new int[] { Color.argb(190, 186, 214, 255),
                Color.argb(90, 124, 58, 237), Color.argb(0, 124, 58, 237) }, new float[] { 0f, 0.45f, 1f }, Shader.TileMode.CLAMP));
            c.drawCircle(bx, by, star * 4.5f * k, paint);
            paint.setShader(null);
            paint.setColor(Color.WHITE);
            c.drawCircle(bx, by, star * k, paint);
        }

        // the shine at the top left
        c.save();
        c.rotate(-18f, left + s * 0.41f, top + s * 0.19f);
        RectF shine = new RectF(left + s * 0.20f, top + s * 0.09f, left + s * 0.62f, top + s * 0.29f);
        paint.setShader(new LinearGradient(0, shine.top, 0, shine.bottom, Color.argb(110, 255, 255, 255), Color.argb(0, 255, 255, 255),
            Shader.TileMode.CLAMP));
        c.drawOval(shine, paint);
        c.restore();

        // the rim: dark at the bottom right, a violet edge
        paint.setShader(new RadialGradient(left + s * 0.42f, top + s * 0.38f, s * 0.68f, new int[] { Color.argb(0, 0, 0, 0),
            Color.argb(0, 0, 0, 0), Color.argb(130, 4, 6, 26) }, new float[] { 0f, 0.72f, 1f }, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, r, paint);
        c.restore();

        paint.setShader(null);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(Math.max(1f, s * 0.012f));
        paint.setColor(Color.argb(128, 186, 214, 255));
        c.drawCircle(cx, cy, r - paint.getStrokeWidth() / 2f, paint);
        paint.setStyle(Paint.Style.FILL);
    }

    /** 0..1 for belt star i, each a little later than the one before (like the app's 0 / .22 / .44 s delays) */
    private float phase(int i) {
        float p = pulse - i * 0.14f;
        if (p < 0f) p += 1f;
        return Math.max(0f, Math.min(1f, p));
    }
}
