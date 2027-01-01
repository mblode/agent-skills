---
title: Use Metrics Kerning, Adjust Tracking First
impact: MEDIUM
tags: kerning, tracking, metrics, optical, letter-spacing
---

## Use Metrics Kerning, Adjust Tracking First

Use the font's built-in kern tables (metrics kerning), not optical kerning: quality fonts ship crafted kern pairs. Adjust overall tracking (letter-spacing) before individual pairs. Reserve manual kerning for large display type and logos.

**Incorrect (kerning disabled, or excessive manual adjustment):**

```css
body {
  font-kerning: none; /* drops the font's kern pairs */
}

/* Over-kerning body text */
body {
  letter-spacing: -0.02em;
}
```

**Correct (metrics kerning, tracking adjustments before kerning):**

```css
body {
  font-kerning: normal; /* forces the built-in kern tables on; the default `auto` is not a defect */
}

/* If large heading spacing feels off, adjust tracking first */
h1 {
  letter-spacing: -0.02em; /* tracking adjustment */
}

/* Manual kerning only for logos/display (use spans) */
.logo .letter-A { margin-right: -0.05em; }
```

Use hair (`&hairsp;`) or thin (`&thinsp;`) spaces where spacing feels off but a full adjustment is too much. Accept minor kerning irregularities in body text; they are inherent to the Latin alphabet.
