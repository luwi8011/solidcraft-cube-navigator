# Cube navigator for SolidCraft

A labelled cube for SolidCraft's view navigator (the widget in the top-right corner of the 3D view).
All 12 edges and 8 corners are cut, so the cube has 26 flat faces. Clicking a face turns the view to
look straight at it and fits the whole model on screen: 6 side views, 12 edge views and 8 corner views.

![The cube from four directions](dist/preview.png)

It uses SolidCraft's own **Custom** view navigator, which draws any body in place of the XYZ axes.
Nothing runs beside SolidCraft. Needs SolidCraft 0.53 or newer.

## Install on Windows

Download [`install-cube-navigator.cmd`](https://github.com/luwi8011/solidcraft-cube-navigator/releases/latest/download/install-cube-navigator.cmd)
and double-click it. That's all: it starts SolidCraft if it's closed, and the cube appears in the top-right corner.

Windows may ask whether to run a file from the internet, because the installer isn't signed. It's a plain text
script you can read in Notepad. It downloads nothing and talks only to the SolidCraft window on your computer,
through the local channel SolidCraft opens for AI agents (**Preferences › Assistant › Agents through MCP ›
Let AI agents connect**, on by default).

Your shortcuts, toolbar and other settings stay as they are. They are saved together with the cube as a
settings profile named **Cube navigator**.

## Install by hand

For macOS and Linux, or if you'd rather not run a script.

### Settings profile

1. Download [`cube-navigator.solidcraft-profile.json`](https://github.com/luwi8011/solidcraft-cube-navigator/releases/latest/download/cube-navigator.solidcraft-profile.json).
2. In SolidCraft open **Preferences › General › Settings profiles** and click **Import…**. Pick the file.
3. Choose **Cube navigator** in **Active profile**, then click **OK**.

The profile sets four things: the cube as the navigator, **Custom** style, the cube's own colours
(**Modeled**), and **Fit the model after a navigator view change**. It keeps the navigator's orbit
arrows and Home button.

> **Update to SolidCraft 0.69.1 or newer first.** Older versions can reset your custom keyboard shortcuts,
> toolbar and S box favourites when you apply this profile
> ([tangency-labs/solidcraft#34089](https://github.com/tangency-labs/solidcraft/issues/34089)).
> The Windows installer and the design file below keep them on older versions too.

### Design file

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
  `python scripts/make_installer.py` then packs the profile into the Windows installer (`scripts/install.cmd`).
  `dist/cube-navigator.sc` is `dist/cube-navigator.step` imported and saved by SolidCraft 0.53:
  `solidcraft-cli run dist/cube-navigator.step --save dist/cube-navigator.sc`.
- Clicking a label gives the same view as clicking its side: each label is a flat face parallel to it.

## Licence

MIT. Not affiliated with SolidCraft or tangency-labs.
