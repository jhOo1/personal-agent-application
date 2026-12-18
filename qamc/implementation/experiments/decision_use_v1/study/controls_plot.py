"""Figure 3. Matched advice, correspondence and judgment comparisons."""
from plot_style import Plot, INK, MUTED, BASE, BLUE, TEAL, PURPLE, LIGHT, SLATE


def draw(path, advice, letters, by_grader):
    p = Plot(path, 480, 140, "Rewrite allocation, preference adherence and edit evidence")
    bottom = 113

    def panel(left, tag, name, metric, accent, maximum, ticks):
        def scale(value):
            if not 0 <= value <= maximum:
                raise ValueError(f"{name}: value {value} outside axis")
            return bottom - 78*value/maximum

        p.text(left, 11, tag, 10.8, accent, True, align=0)
        p.text(left+16, 11, name, 10.8, INK, True, align=0, limit=136)
        p.text(left, 23, metric, 9.1, MUTED, align=0, limit=154)
        for t in ticks:
            y = scale(t)
            p.text(left+16, y+2.7, str(t), 8.2, MUTED, align=1)
            if t:
                p.line(left+20, y, left+151, y, dashed=True)
        p.line(left+20, bottom, left+151, bottom, BASE, .65)
        return scale

    # The unlimited control has a different budget from the adjacent two policies.
    a = panel(1, "(a)", "Rewrite allocation", "Correct profiles (out of 240)", BLUE,
              240, (0, 60, 120, 180, 240))
    scores = [("All", 108, advice["all"]["correct"], LIGHT),
              ("Uniform", 20, advice["initial"]+advice["uniform_expected_net"], SLATE),
              ("QAMC", 20, advice["second_D"]["correct"], BLUE)]
    for x, (name, edits, value, fill) in zip((43, 87, 130), scores, strict=True):
        p.bar(x, bottom, a(value), 25, fill)
        p.text(x, a(value)-3, f"{value:g}", 9.6, INK, True, knockout=True)
        p.text(x, 124, name, 9.2, INK, True)
        p.text(x, 135, f"{edits} edits", 8.5, MUTED)

    b = panel(164, "(b)", "Preference adherence", "Requirements met (out of 702)", TEAL,
              702, (0, 200, 400, 600))
    for x, grader in ((216, "Qwen"), (282, "DeepSeek")):
        for dx, key, label, fill in ((-15, "full", "Full", SLATE), (15, "filtered", "Filtered", TEAL)):
            value = letters[grader][key]
            p.bar(x+dx, bottom, b(value), 23, fill)
            p.text(x+dx, b(value)-3, str(value), 9.6, INK, True, knockout=True)
            p.text(x+dx, 123, label, 8.4, MUTED)
        p.text(x, 135, grader, 9.2, INK, True)

    c = panel(327, "(c)", "Evidence for revision", "Mean gain (percentage points)", PURPLE,
              6, (0, 2, 4, 6))
    for x, label, model in ((369, "Qwen", "qwen3.8-flash-next"), (412, "GLM", "glm-5.3-flash"),
                            (456, "DeepSeek", "deepseek-flash")):
        change = by_grader[model]["changes"]["combined"]
        value = change["mean"]
        low, high = change["ci"]["mean"]
        p.bar(x, bottom, c(value), 25, PURPLE)
        p.interval(x, c(high), c(low))
        p.text(x, c(high)-4, f"{value:+.2f}", 9.6, INK, True, knockout=True)
        p.text(x, 124, label, 9.2, INK, True)
    p.text(412, 135, "160 fixed edits", 8.5, MUTED)
    p.save()
