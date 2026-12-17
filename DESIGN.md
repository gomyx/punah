# punah design notes

These design notes explain why punah keeps its hue summary report sorted, small and free of runtime dependencies.

Covers hue summary for color values. Out of scope: everything else.

- Reproducible output, ordered findings.
- Offline, no packages beyond the standard library.
- Named CSS colors differ slightly from X11 names with the same spelling, so this case is handled explicitly.
