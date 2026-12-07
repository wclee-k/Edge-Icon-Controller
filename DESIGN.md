# Edge Icon Controller visual system

Mode: Operate. The approved desktop usage mockup is the visual authority.

## Tokens

- Panel: `#20242b`, 100% default window opacity, thin border `#59606b`, 19px radius.
- Main text: `#f4f6fa`; secondary text `#aab4c3`.
- Hover: `#304d79`; selection border `#6b9ef8`; edge handle `#477ed1`.
- Rail: 88 logical px for one column, 164 for two columns. 76px item height.
- Icon: 44px; label: Malgun Gothic 8pt. Settings: Malgun Gothic, 13px.
- Edge opening/closing: 170ms OutCubic. Leave delay: 650ms.

## Structure and behavior

Default hollow half-ring dial with a translucent gray face, shaded bevel and lit inner/outer rims.
Icons retain their original colors and transparency with raised edges and shadows.
Optional bar mode has a top pin, scrollable icon grid and a bottom settings control.
The pin and settings boxes match in compact size; there is no dock plus button.
No headers or decorative copy on the actual sidebar. Settings open in a separate native dialog.
The blue handle appears when the pointer reaches the selected screen edge. Clicking it opens
the panel and focuses it for Esc dismissal. Optional hover opening is shared across monitors. Screen selection, edge and vertical offset respect
the monitor's working area. Adding a seventh item switches to a two-column grid.

## Fidelity limits

The native panel is opaque charcoal, not an image of the reference or a wallpaper overlay.
Windows scaling controls its physical pixel size. Website content opens in the user's own browser.
Shortcuts and keyboard macro controls are intentionally absent by user request.
