# Strategy — Draw the Cutest Puppy

## The idea

One front-facing portrait of a golden puppy, filling the frame, looking
straight at the viewer. The judge picks the cuter image at first glance, so
everything is built for an instant "aww": an oversized head, huge round
glossy eyes, floppy ears, a tiny pink tongue, rosy cheeks, and little paws
with toe beans at the bottom edge. No text in the image — the cuteness is
shown, not explained.

## Why this should read as cute

- **Baby proportions.** The head is far bigger than the body, the eyes are
  huge relative to the face, and the paws are small — the classic
  kindchenschema triggers for "aww".
- **Eye contact.** Both eyes stare straight out of the picture, with a big
  white highlight in each so they look wet, alive and curious.
- **Floppy ears.** Long drooping ears in a darker golden brown frame the
  face and instantly say "puppy", not "dog".
- **Warm, soft palette.** Golden fur, cream muzzle and chest, pink blush
  and tongue, a red collar for one strong accent — warm and gentle, never
  harsh. The background is a soft cream gradient with faint pastel bokeh,
  so the puppy pops without any clutter competing with it.
- **A distinctive marking.** A brown patch over the puppy's left eye and a
  light blaze down the forehead make this puppy a character, not a generic
  clip-art dog. The little red collar with a gold tag adds a story: this is
  somebody's beloved pet.
- **Craft details.** Procedural fur strokes along the head, ear and chest
  outlines, soft feathered shadows (a ground shadow and soft rims), glossy
  highlights on the eyes and nose, whisker dots, and two tiny sparkles for
  charm. Everything is layered so edges feel soft and hand-drawn rather
  than flat vector shapes.

## How it is drawn

`main.py` is pure Python standard library (no Pillow, no network). It
contains a tiny software rasterizer — scanline ellipse and polygon fills
with anti-aliased edges, layered feathered ellipses for soft shadows and
glows, thick-line stamping, and a seeded procedural fur generator — plus a
hand-written PNG encoder (`zlib` + `struct`). The picture is fully
deterministic (fixed random seed), renders in about 11 seconds, and the
output is a valid 1024×1024 PNG well under the 1 MiB gate.
