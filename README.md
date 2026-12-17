# Cube navigator for SolidCraft

A labelled cube for SolidCraft's view navigator (the widget in the top-right corner of the 3D view).
All 12 edges and 8 corners are cut, so the cube has 26 flat faces. Clicking a face turns the view to
look straight at it and fits the whole model on screen: 6 side views, 12 edge views and 8 corner views.

![The cube from four directions](dist/preview.png)

Also on the [SolidCraft Workshop](https://workshop.solidcraft.io/model/luwi8011/cube-navigator) (the design file).

It uses SolidCraft's own **Custom** view navigator, which draws any body in place of the XYZ axes.
Nothing runs beside SolidCraft, and nothing needs to be installed or uninstalled.

## Install: settings profile (one file)

1. Download [`cube-navigator.solidcraft-profile.json`](https://github.com/luwi8011/solidcraft-cube-navigator/releases/latest/download/cube-navigator.solidcraft-profile.json).
2. In SolidCraft open **Preferences › General › Settings profiles** and click **Import…**. Pick the file.
3. Choose **Cube navigator** in **Active profile**, then click **OK**.

The profile sets four things: the cube as the navigator, **Custom** style, the cube's own colours
(**Modeled**), and **Fit the model after a navigator view change**. It keeps the navigator's orbit
arrows and Home button.

> **Warning: custom shortcuts.** SolidCraft 0.59 and older reset your custom keyboard shortcuts,
> toolbar and S box favourites when they apply a profile that doesn't list them, and this profile
> lists none. If you changed any of those, use the design file below instead. The fix is proposed
> upstream: [tangency-labs/solidcraft#34089](https://github.com/tangency-labs/solidcraft/issues/34089).

## Install: design file (no side effects)

1. Download [`cube-navigator.sc`](https://github.com/luwi8011/solidcraft-cube-navigator/releases/latest/download/cube-navigator.sc) and open it in SolidCraft.
2. Right-click the navigator in the top-right corner and choose **Custom**.
3. Click the cube in the view. Set **Texture** to **Modeled**, then click **OK**.
4. Optional: **Preferences › Navigation › Fit the model after a navigator view change** centres
   the whole model after every click, as the cube on other CAD apps does.

SolidCraft keeps a copy of the cube with your preferences, so you can close the design afterwards.
In this version the labels are engraved, because SolidCraft joins faces that lie in one plane.

## Remove

Right-click the navigator and choose **Axes**.

## Notes

- The labels assume Z is up (SolidCraft's default). With **Y up** in Preferences, the labels
  are on the wrong sides.
- Make your own version (colours, cut size, label size) with the generator:
  `python scripts/make_cube.py --help`. It needs [build123d](https://github.com/gumyr/build123d) and
  writes everything in `dist/`. Labels use DejaVu Sans Bold (Bitstream Vera licence).
  `dist/cube-navigator.sc` is `dist/cube-navigator.step` imported and saved by SolidCraft 0.53:
  `solidcraft-cli run dist/cube-navigator.step --save dist/cube-navigator.sc`.
- Clicking a label gives the same view as clicking its side: each label is a flat face parallel to it.

## Licence

MIT. Not affiliated with SolidCraft or tangency-labs.
